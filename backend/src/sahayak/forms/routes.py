from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth.routes import CurrentUser
from sahayak.core.config import Settings
from sahayak.core.db import get_session
from sahayak.dialog.engine import DialogState, Event
from sahayak.dialog.routes import EventOut, owned_conversation, record_events
from sahayak.eligibility.engine import Status as Eligibility
from sahayak.eligibility.engine import evaluate
from sahayak.eligibility.schemes import SCHEMES
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.models import Application

router = APIRouter(prefix="/api/conversations/{conversation_id}/application", tags=["forms"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
Clock = Callable[[], datetime]


def system_clock() -> datetime:
    return datetime.now(UTC)


def get_clock(request: Request) -> Clock:
    clock: Clock = getattr(request.app.state, "clock", system_clock)
    return clock


ClockDep = Annotated[Clock, Depends(get_clock)]


class StartRequest(BaseModel):
    scheme_id: str = Field(min_length=1, max_length=64)


class ValuesRequest(BaseModel):
    values: dict[str, Any] = Field(min_length=1, max_length=40)


class ConsentRequest(BaseModel):
    agree: bool


class OtpRequest(BaseModel):
    code: str = Field(pattern=r"^\d{6}$")


class ApplicationOut(BaseModel):
    application: dict[str, Any]
    events: list[EventOut]
    demo_code: str | None = None


def flow_error(exc: FlowError) -> JSONResponse:
    body: dict[str, Any] = {"detail": exc.en, "detail_hi": exc.hi}
    if exc.field:
        body["field"] = exc.field
    return JSONResponse(body, status_code=exc.status)


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _strip_codes(events: list[Event], settings: Settings) -> tuple[list[Event], str | None]:
    demo: str | None = None
    clean: list[Event] = []
    for event in events:
        payload = dict(event.payload)
        code = payload.pop("_code", None)
        if code is not None:
            if settings.sms_api_key is None and not settings.shows_demo_otp:
                raise FlowError(
                    503,
                    "SMS key not set, so the code cannot be sent.",
                    "SMS की चाबी सेट नहीं है, इसलिए कोड नहीं भेजा जा सकता।",
                )
            if settings.sms_api_key is None:
                demo = str(code)
        clean.append(Event(type=event.type, payload=payload))
    return clean, demo


async def active_application(session: AsyncSession, conversation_id: str) -> Application | None:
    rows = await session.scalars(
        select(Application)
        .where(Application.conversation_id == conversation_id)
        .order_by(Application.created_at.desc())
    )
    for row in rows:
        if row.status not in {flow.Status.cancelled, flow.Status.submitted}:
            return row
    return None


async def _require_active(session: AsyncSession, conversation_id: str) -> Application:
    application = await active_application(session, conversation_id)
    if application is None:
        raise FlowError(404, "There is no open application.", "कोई खुला आवेदन नहीं है।")
    return application


async def _save(
    request: Request,
    session: AsyncSession,
    conversation_id: str,
    user_id: str,
    application: Application,
    state: ApplicationState,
    events: list[Event],
) -> ApplicationOut:
    stored, demo = _strip_codes(events, _settings(request))
    conversation = await owned_conversation(session, conversation_id, user_id)
    application.state = state.model_dump(mode="json")
    application.status = state.status
    dialog = DialogState.model_validate(conversation.state)
    out = await record_events(session, conversation, dialog, stored)
    return ApplicationOut(application=flow.snapshot(state), events=out, demo_code=demo)


@router.post("", status_code=status.HTTP_201_CREATED)
async def start_application(
    conversation_id: str,
    body: StartRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
) -> ApplicationOut:
    conversation = await owned_conversation(session, conversation_id, user.id)
    dialog = DialogState.model_validate(conversation.state)
    results = {r.scheme_id: r for r in evaluate(dialog.profile)}
    result = results.get(body.scheme_id)
    if result is None or result.status != Eligibility.eligible:
        raise FlowError(
            409,
            "The rules do not show this scheme as eligible yet.",
            "नियमों के हिसाब से यह योजना अभी आपके लिए तय नहीं हुई है।",
        )
    if await active_application(session, conversation_id) is not None:
        raise FlowError(409, "An application is already open.", "एक आवेदन पहले से खुला है।")
    group = next(s.exclusive_group for s in SCHEMES if s.id == body.scheme_id)
    if group:
        siblings = {s.id for s in SCHEMES if s.exclusive_group == group}
        taken = await session.scalar(
            select(Application.id).where(
                Application.user_id == user.id,
                Application.scheme_id.in_(siblings),
                Application.status == flow.Status.submitted,
            )
        )
        if taken:
            raise FlowError(
                409,
                "Only one of these pensions can be taken, and one is already submitted.",
                "इनमें से एक ही पेंशन मिलती है, और एक का आवेदन हो चुका है।",
            )
    state, events = flow.open_application(
        body.scheme_id, dialog.profile.model_dump(mode="json", exclude_none=True), user.name
    )
    application = Application(
        user_id=user.id,
        conversation_id=conversation_id,
        scheme_id=body.scheme_id,
        status=state.status,
        state=state.model_dump(mode="json"),
    )
    session.add(application)
    return await _save(request, session, conversation_id, user.id, application, state, events)


@router.get("")
async def get_application(
    conversation_id: str, user: CurrentUser, session: SessionDep
) -> dict[str, Any]:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    return flow.snapshot(ApplicationState.model_validate(application.state))


@router.put("/values")
async def put_values(
    conversation_id: str,
    body: ValuesRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    today: date = clock().date()
    state, events = flow.set_values(
        ApplicationState.model_validate(application.state), body.values, today
    )
    return await _save(request, session, conversation_id, user.id, application, state, events)


@router.post("/consent")
async def give_consent(
    conversation_id: str,
    body: ConsentRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    state, events = flow.consent(
        ApplicationState.model_validate(application.state), body.agree, clock()
    )
    return await _save(request, session, conversation_id, user.id, application, state, events)


@router.post("/otp/resend")
async def resend_code(
    conversation_id: str, request: Request, user: CurrentUser, session: SessionDep, clock: ClockDep
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    state, events = flow.resend_otp(ApplicationState.model_validate(application.state), clock())
    return await _save(request, session, conversation_id, user.id, application, state, events)


@router.post("/otp")
async def check_code(
    conversation_id: str,
    body: OtpRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    state, events = flow.verify_otp(
        ApplicationState.model_validate(application.state), body.code, clock()
    )
    return await _save(request, session, conversation_id, user.id, application, state, events)


@router.post("/cancel")
async def cancel_application(
    conversation_id: str, request: Request, user: CurrentUser, session: SessionDep
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id)
    application = await _require_active(session, conversation_id)
    state, events = flow.cancel(ApplicationState.model_validate(application.state))
    return await _save(request, session, conversation_id, user.id, application, state, events)
