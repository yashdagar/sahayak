from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from tests.conftest import MakeClient, signup


async def test_responses_carry_security_headers(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["content-security-policy"]


async def test_auth_endpoints_are_rate_limited_per_client(make_client: MakeClient) -> None:
    async with make_client(auth_rate_limit=2) as client:
        for _ in range(2):
            await client.post(
                "/api/auth/login", json={"email": "a@example.com", "password": "Wrong2026pass"}
            )

        response = await client.post(
            "/api/auth/login", json={"email": "a@example.com", "password": "Wrong2026pass"}
        )

    assert response.status_code == 429
    assert int(response.headers["retry-after"]) >= 1


async def test_oversized_bodies_are_rejected(make_client: MakeClient) -> None:
    async with make_client(max_body_bytes=200) as client:
        response = await signup(client, name="x" * 500)

    assert response.status_code == 413


async def test_cors_allows_only_configured_origins(make_client: MakeClient) -> None:
    async with make_client(cors_origins="http://localhost:3000") as client:
        allowed = await client.options(
            "/api/auth/login",
            headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"},
        )
        blocked = await client.options(
            "/api/auth/login",
            headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
        )

    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "access-control-allow-origin" not in blocked.headers


def test_outside_production_a_short_jwt_secret_is_replaced_with_a_strong_one() -> None:
    from sahayak.core.config import Settings

    settings = Settings(_env_file=None, jwt_secret="")

    assert len(settings.jwt_secret) >= 32


@pytest.mark.parametrize("secret", [None, "too-short"])
def test_production_refuses_to_start_without_a_strong_jwt_secret(
    secret: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sahayak.core.config import Settings

    monkeypatch.delenv("JWT_SECRET", raising=False)
    given: dict[str, Any] = {} if secret is None else {"jwt_secret": secret}

    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(_env_file=None, environment="production", **given)
