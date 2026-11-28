import httpx
from fakeredis import FakeAsyncRedis

from sahayak.core.rate_limit import SlidingWindowLimiter
from tests.conftest import MakeClient, signup


async def test_health_responds_ok(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "database": True, "redis": True}


async def test_responses_carry_security_headers(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["content-security-policy"]


async def test_config_reports_optional_features_off_without_keys(
    client: httpx.AsyncClient,
) -> None:
    response = await client.get("/api/config")

    assert response.json() == {
        "features": {"sarvam": False, "llm": False, "memory": False, "sms": False, "demo_otp": True}
    }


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


async def test_global_rate_limit_applies_to_every_route(make_client: MakeClient) -> None:
    async with make_client(global_rate_limit=3) as client:
        statuses = [(await client.get("/api/config")).status_code for _ in range(4)]

    assert statuses == [200, 200, 200, 429]


async def test_health_is_exempt_from_the_global_rate_limit(make_client: MakeClient) -> None:
    async with make_client(global_rate_limit=1) as client:
        statuses = [(await client.get("/api/health")).status_code for _ in range(3)]

    assert statuses == [200, 200, 200]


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


async def test_limiter_frees_capacity_once_the_window_passes() -> None:
    now = [0.0]
    limiter = SlidingWindowLimiter(FakeAsyncRedis(decode_responses=True), clock=lambda: now[0])

    first = await limiter.hit("k", limit=1, window=10)
    blocked = await limiter.hit("k", limit=1, window=10)
    now[0] = 10.5
    later = await limiter.hit("k", limit=1, window=10)

    assert first is None
    assert blocked == 10
    assert later is None


async def test_limiter_counts_keys_independently() -> None:
    limiter = SlidingWindowLimiter(FakeAsyncRedis(decode_responses=True), clock=lambda: 0.0)

    await limiter.hit("a", limit=1, window=10)

    assert await limiter.hit("b", limit=1, window=10) is None


def test_a_missing_or_short_jwt_secret_is_replaced_with_a_strong_one() -> None:
    from sahayak.core.config import Settings

    settings = Settings(_env_file=None, jwt_secret="")

    assert len(settings.jwt_secret) >= 32
