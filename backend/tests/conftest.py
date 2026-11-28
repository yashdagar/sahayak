import asyncio
import uuid
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from fakeredis import FakeAsyncRedis

from sahayak.core.config import Settings
from sahayak.core.migrations import upgrade
from sahayak.dialog.understanding import Understander
from sahayak.main import create_app

MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


async def add_idempotency_key(request: httpx.Request) -> None:
    if request.method in MUTATING and "idempotency-key" not in request.headers:
        request.headers["Idempotency-Key"] = uuid.uuid4().hex


class ClientContext:
    def __init__(
        self,
        settings: Settings,
        understander: Understander | None = None,
        redis: FakeAsyncRedis | None = None,
        auto_idempotency: bool = True,
    ) -> None:
        self.settings = settings
        self.redis = redis or FakeAsyncRedis(decode_responses=True)
        self.app = create_app(settings, understander, self.redis)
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
        understander: Understander | None = None,
        auto_idempotency: bool = True,
        redis: FakeAsyncRedis | None = None,
        **overrides: Any,
    ) -> ClientContext:
        settings = Settings(
            _env_file=None,
            database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
            jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
            **overrides,
        )
        return ClientContext(settings, understander, redis, auto_idempotency)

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
