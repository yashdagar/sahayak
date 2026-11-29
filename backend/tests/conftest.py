import asyncio
import logging
import uuid
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fakeredis import FakeAsyncRedis

from sahayak.agents.llm import LanguageModel
from sahayak.agents.session import Session, Stored
from sahayak.auth.mailer import Mailer
from sahayak.core.config import Settings
from sahayak.core.logging import JsonFormatter
from sahayak.core.migrations import upgrade
from sahayak.eligibility.engine import catalog_key
from sahayak.main import create_app
from sahayak.speech.sarvam import Speech

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


async def add_idempotency_key(request: httpx.Request) -> None:
    if request.method in MUTATING and "idempotency-key" not in request.headers:
        request.headers["Idempotency-Key"] = uuid.uuid4().hex


class ClientContext:
    def __init__(
        self,
        settings: Settings,
        model: LanguageModel | None = None,
        redis: FakeAsyncRedis | None = None,
        auto_idempotency: bool = True,
        speech: Speech | None = None,
        mailer: Mailer | None = None,
    ) -> None:
        self.settings = settings
        self.redis = redis or FakeAsyncRedis(decode_responses=True)
        self.app = create_app(settings, model, self.redis, speech, mailer)
        self.auto_idempotency = auto_idempotency
        self._lifespan = self.app.router.lifespan_context(self.app)
        self.client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> httpx.AsyncClient:
        await asyncio.to_thread(upgrade, self.settings.database_url)
        await self._lifespan.__aenter__()
        transport = httpx.ASGITransport(app=self.app)
        hooks = {"request": [add_idempotency_key]} if self.auto_idempotency else {}
        self.client = httpx.AsyncClient(
            transport=transport, base_url="http://test", event_hooks=hooks
        )
        return self.client

    async def __aexit__(self, *exc: object) -> None:
        assert self.client is not None
        await self.client.aclose()
        await self._lifespan.__aexit__(None, None, None)


MakeClient = Callable[..., ClientContext]


@pytest.fixture
def make_client(tmp_path: Path) -> MakeClient:
    def factory(
        model: LanguageModel | None = None,
        auto_idempotency: bool = True,
        redis: FakeAsyncRedis | None = None,
        speech: Speech | None = None,
        mailer: Mailer | None = None,
        **overrides: Any,
    ) -> ClientContext:
        settings = Settings(
            _env_file=None,
            database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
            jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
            **overrides,
        )
        return ClientContext(settings, model, redis, auto_idempotency, speech, mailer)

    return factory


@pytest.fixture
async def client(make_client: MakeClient) -> AsyncIterator[httpx.AsyncClient]:
    async with make_client() as c:
        yield c


async def signup(
    client: httpx.AsyncClient,
    email: str = "kamla@example.com",
    password: str = "Gaon2026pension",
    name: str = "Kamla Devi",
) -> httpx.Response:
    return await client.post(
        "/api/auth/signup", json={"name": name, "email": email, "password": password}
    )


async def bearer(client: httpx.AsyncClient, email: str = "kamla@example.com") -> dict[str, str]:
    token = (await signup(client, email=email)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def new_conversation(client: httpx.AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/api/conversations", headers=headers)
    return str(response.json()["conversation"]["id"])


def finished_with(profile: dict[str, Any]) -> dict[str, Any]:
    """A stored conversation that ended with these facts confirmed (engine or catalog keys)."""
    confirmed = {catalog_key(k): v for k, v in profile.items()}
    return Stored(state="done", session=Session(confirmed=confirmed)).model_dump(mode="json")


@pytest.fixture
def log_lines() -> Iterator[list[str]]:
    lines: list[str] = []

    class Collect(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(self.format(record))

    handler = Collect()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger("sahayak")
    root.addHandler(handler)
    previous = root.level
    root.setLevel(logging.DEBUG)
    yield lines
    root.removeHandler(handler)
    root.setLevel(previous)
