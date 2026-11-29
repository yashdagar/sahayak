from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from math import ceil

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy import text

from sahayak.agents.flow import build_machine
from sahayak.agents.llm import LanguageModel
from sahayak.agents.providers.select import language_model
from sahayak.auth.mailer import Mailer, default_mailer
from sahayak.auth.routes import router as auth_router
from sahayak.auth.service import AuthError
from sahayak.core.config import Settings, get_settings
from sahayak.core.db import Database
from sahayak.core.idempotency import IdempotencyMiddleware
from sahayak.core.logging import RequestLoggingMiddleware, configure_logging
from sahayak.core.middleware import (
    BodySizeLimitMiddleware,
    GlobalRateLimitMiddleware,
    SecurityHeadersMiddleware,
)
from sahayak.core.models import load_models
from sahayak.core.rate_limit import SlidingWindowLimiter
from sahayak.core.redis import create_redis
from sahayak.dialog.routes import router as dialog_router
from sahayak.dialog.understanding import UnderstandingUnavailable
from sahayak.documents.routes import router as documents_router
from sahayak.eligibility.routes import router as eligibility_router
from sahayak.forms.flow import FlowError
from sahayak.forms.mine import router as mine_router
from sahayak.forms.resume import router as resume_router
from sahayak.forms.routes import flow_error
from sahayak.forms.routes import router as forms_router
from sahayak.memory.mem0 import Mem0
from sahayak.mockgov import apisetu as mock_apisetu
from sahayak.mockgov import edistrict as mock_edistrict
from sahayak.mockgov import index as mock_index
from sahayak.mockgov import nfsa as mock_nfsa
from sahayak.mockgov import sspy as mock_sspy
from sahayak.portal.http import HttpPortal
from sahayak.portal.mock import MockPortal
from sahayak.portal.routes import conversation_router as portal_conversation_router
from sahayak.portal.routes import router as portal_router
from sahayak.speech.routes import router as speech_router
from sahayak.speech.sarvam import SarvamSpeech, Speech, SpeechUnavailable

load_models()


def default_model(settings: Settings) -> LanguageModel | None:
    return language_model(settings) if settings.has_llm else None


def default_speech(settings: Settings) -> Speech | None:
    if not settings.sarvam_api_key:
        return None
    return SarvamSpeech(
        settings.sarvam_api_key,
        stt_model=settings.sarvam_stt_model,
        tts_model=settings.sarvam_tts_model,
        voices={"hi-IN": settings.sarvam_voice_hi, "en-IN": settings.sarvam_voice_en},
        pace=settings.sarvam_pace,
    )


def create_app(
    settings: Settings | None = None,
    model: LanguageModel | None = None,
    redis: Redis | None = None,
    speech: Speech | None = None,
    mailer: Mailer | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging()
    redis_client = redis or create_redis(settings.redis_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        await app.state.db.dispose()
        await redis_client.aclose()

    is_prod = settings.environment == "production"
    app = FastAPI(
        title="Sahayak API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if is_prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/api/openapi.json",
    )
    app.state.settings = settings
    app.state.db = Database(settings.database_url)
    app.state.redis = redis_client
    app.state.limiter = SlidingWindowLimiter(redis_client)
    app.state.model = model or default_model(settings)
    app.state.speech = speech or default_speech(settings)
    app.state.mailer = mailer or default_mailer(settings)
    app.state.machine = build_machine()
    app.state.memory = (
        Mem0(settings.mem0_api_key, settings.mem0_base_url, httpx.AsyncClient())
        if settings.mem0_api_key
        else None
    )
    app.state.portal = MockPortal(settings.portal_mock_step_seconds, settings.portal_mock_down)
    if settings.portal_mode == "mockgov" and settings.mockgov_on:
        app.state.portal = HttpPortal(
            httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://mockgov")
        )

    app.add_middleware(IdempotencyMiddleware)
    app.add_middleware(GlobalRateLimitMiddleware)
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Idempotent-Replayed", "Retry-After"],
        max_age=600,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

    @app.exception_handler(AuthError)
    async def auth_error(_: Request, exc: AuthError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status == 401 else None
        return JSONResponse({"detail": exc.detail}, status_code=exc.status, headers=headers)

    @app.exception_handler(FlowError)
    async def form_flow_error(_: Request, exc: FlowError) -> JSONResponse:
        return flow_error(exc)

    @app.exception_handler(SpeechUnavailable)
    async def speech_unavailable(_: Request, exc: SpeechUnavailable) -> JSONResponse:
        headers = None if exc.retry_after is None else {"Retry-After": str(ceil(exc.retry_after))}
        return JSONResponse(
            {"detail": exc.detail, "code": "speech_unavailable"}, 503, headers=headers
        )

    @app.exception_handler(UnderstandingUnavailable)
    async def understanding_unavailable(_: Request, exc: UnderstandingUnavailable) -> JSONResponse:
        headers = None if exc.retry_after is None else {"Retry-After": str(ceil(exc.retry_after))}
        return JSONResponse(
            {"detail": exc.detail, "code": "understanding_unavailable"}, 503, headers=headers
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        fields = [
            {"field": ".".join(str(p) for p in err["loc"][1:]), "message": err["msg"]}
            for err in exc.errors()
        ]
        return JSONResponse({"detail": "Invalid request.", "fields": fields}, status_code=422)

    @app.get("/api/health")
    async def health() -> JSONResponse:
        checks = {"database": False, "redis": False}
        try:
            async with app.state.db.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            checks["database"] = True
        except Exception:
            checks["database"] = False
        try:
            checks["redis"] = bool(await redis_client.ping())
        except Exception:
            checks["redis"] = False
        ok = all(checks.values())
        return JSONResponse({"ok": ok, **checks}, status_code=200 if ok else 503)

    @app.get("/api/config")
    async def config() -> dict[str, object]:
        return {"features": settings.features}

    app.include_router(auth_router)
    app.include_router(eligibility_router)
    app.include_router(resume_router)
    app.include_router(dialog_router)
    app.include_router(forms_router)
    app.include_router(mine_router)
    app.include_router(portal_router)
    app.include_router(documents_router)
    app.include_router(portal_conversation_router)
    app.include_router(speech_router)
    if settings.mockgov_on:
        for mock in (mock_index, mock_sspy, mock_edistrict, mock_nfsa, mock_apisetu):
            app.include_router(mock.router)
    return app


app = create_app()
