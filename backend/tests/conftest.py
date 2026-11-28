from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import httpx
import pytest

from sahayak.core.config import Settings
from sahayak.dialog.understanding import Understander
from sahayak.main import create_app


class ClientContext:
    def __init__(self, settings: Settings, understander: Understander | None = None) -> None:
        self.app = create_app(settings, understander)
        self._lifespan = self.app.router.lifespan_context(self.app)
        self.client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> httpx.AsyncClient:
        await self._lifespan.__aenter__()
        transport = httpx.ASGITransport(app=self.app)
        self.client = httpx.AsyncClient(transport=transport, base_url="http://test")
        return self.client

    async def __aexit__(self, *exc: object) -> None:
        assert self.client is not None
        await self.client.aclose()
        await self._lifespan.__aexit__(None, None, None)


MakeClient = Callable[..., ClientContext]


@pytest.fixture
def make_client(tmp_path: Path) -> MakeClient:
    def factory(understander: Understander | None = None, **overrides: Any) -> ClientContext:
        settings = Settings(
            _env_file=None,
            database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
            jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
            **overrides,
        )
        return ClientContext(settings, understander)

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
