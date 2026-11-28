import json
import logging

import httpx
import pytest
from fakeredis import FakeAsyncRedis, FakeServer

from sahayak.auth.sessions import RefreshSessions, SessionExpired
from tests.conftest import MakeClient, signup


async def bearer(client: httpx.AsyncClient) -> dict[str, str]:
    token = (await signup(client)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_a_mutating_call_without_an_idempotency_key_is_refused(
    make_client: MakeClient,
) -> None:
    async with make_client(auto_idempotency=False) as client:
        response = await client.post("/api/conversations", headers=await bearer(client))

    assert response.status_code == 400
    assert response.json()["code"] == "idempotency_key_required"


async def test_auth_endpoints_do_not_need_an_idempotency_key(make_client: MakeClient) -> None:
    async with make_client(auto_idempotency=False) as client:
        response = await signup(client)

    assert response.status_code == 201


async def test_reads_do_not_need_an_idempotency_key(make_client: MakeClient) -> None:
    async with make_client(auto_idempotency=False) as client:
        response = await client.get("/api/health")

    assert response.status_code == 200


async def test_retrying_with_the_same_key_replays_the_first_response(
    make_client: MakeClient,
) -> None:
    async with make_client() as client:
        headers = {**await bearer(client), "Idempotency-Key": "retry-key-0001"}
        first = await client.post("/api/conversations", headers=headers)
        again = await client.post("/api/conversations", headers=headers)
        listing = await client.get(
            f"/api/conversations/{first.json()['conversation']['id']}/events", headers=headers
        )

    assert again.status_code == first.status_code == 201
    assert again.json() == first.json()
    assert again.headers["idempotent-replayed"] == "true"
    assert len(listing.json()["events"]) == 1


async def test_reusing_a_key_for_a_different_request_is_refused(make_client: MakeClient) -> None:
    async with make_client() as client:
        headers = {**await bearer(client), "Idempotency-Key": "shared-key-0001"}
        await client.post("/api/eligibility", json={"age": 64}, headers=headers)
        other = await client.post("/api/eligibility", json={"age": 30}, headers=headers)

    assert other.status_code == 422
    assert other.json()["code"] == "idempotency_key_reused"


async def test_the_same_key_from_another_user_is_a_separate_request(
    make_client: MakeClient,
) -> None:
    async with make_client() as client:
        kamla = (await signup(client)).json()["access_token"]
        ramesh = (await signup(client, email="ramesh@example.com")).json()["access_token"]
        first = await client.post(
            "/api/conversations",
            headers={"Authorization": f"Bearer {kamla}", "Idempotency-Key": "same-key-0001"},
        )
        second = await client.post(
            "/api/conversations",
            headers={"Authorization": f"Bearer {ramesh}", "Idempotency-Key": "same-key-0001"},
        )

    assert second.status_code == 201
    assert "idempotent-replayed" not in second.headers
    assert second.json()["conversation"]["id"] != first.json()["conversation"]["id"]


async def test_a_request_still_running_with_the_same_key_gets_a_conflict(
    make_client: MakeClient,
) -> None:
    ctx = make_client()
    async with ctx as client:
        headers = await bearer(client)
        await ctx.redis.set(
            next(iter([f"idem:{_owner(headers)}:busy-key-0001"])),
            json.dumps({"state": "pending", "fp": _fp("POST", "/api/conversations", b"")}),
        )
        response = await client.post(
            "/api/conversations", headers={**headers, "Idempotency-Key": "busy-key-0001"}
        )

    assert response.status_code == 409
    assert response.json()["code"] == "idempotency_in_progress"


def _owner(headers: dict[str, str]) -> str:
    from sahayak.core.idempotency import _digest

    return _digest(headers["Authorization"].encode())


def _fp(method: str, path: str, body: bytes) -> str:
    from sahayak.core.idempotency import _digest

    return _digest(method.encode(), path.encode(), body)


async def test_every_response_carries_a_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")

    assert len(response.headers["x-request-id"]) == 32


async def test_a_well_formed_incoming_request_id_is_kept(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health", headers={"X-Request-ID": "trace-abc-123"})

    assert response.headers["x-request-id"] == "trace-abc-123"


async def test_each_request_is_logged_without_secrets_or_bodies(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="sahayak.request")
    logging.getLogger("sahayak").propagate = True

    await client.post(
        "/api/auth/login",
        json={"email": "kamla@example.com", "password": "Gaon2026pension"},
        headers={"Authorization": "Bearer secret-token"},
    )

    record = next(r for r in caplog.records if r.name == "sahayak.request")
    fields = record.fields  # type: ignore[attr-defined]
    assert fields["method"] == "POST"
    assert fields["path"] == "/api/auth/login"
    assert fields["status"] == 401
    assert "duration_ms" in fields
    assert "Gaon2026pension" not in caplog.text
    assert "secret-token" not in caplog.text


async def test_health_fails_when_redis_is_down(make_client: MakeClient) -> None:
    server = FakeServer()
    async with make_client(redis=FakeAsyncRedis(server=server, decode_responses=True)) as client:
        server.connected = False
        response = await client.get("/api/health")

    assert response.status_code == 503
    assert response.json()["redis"] is False


async def test_refresh_sessions_live_in_redis_with_an_expiry() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    sessions = RefreshSessions(redis, ttl_seconds=600)

    await sessions.issue("u1", "f1")

    keys = await redis.keys("rt:*")
    assert len(keys) == 1
    assert 0 < await redis.ttl(keys[0]) <= 600


async def test_a_refresh_token_works_once() -> None:
    sessions = RefreshSessions(FakeAsyncRedis(decode_responses=True), ttl_seconds=600)
    raw = await sessions.issue("u1", "f1")

    info = await sessions.rotate(raw)

    assert (info.user_id, info.family_id) == ("u1", "f1")
    with pytest.raises(SessionExpired):
        await sessions.rotate(raw)


async def test_reusing_a_refresh_token_revokes_its_whole_family() -> None:
    sessions = RefreshSessions(FakeAsyncRedis(decode_responses=True), ttl_seconds=600)
    first = await sessions.issue("u1", "f1")
    await sessions.rotate(first)
    second = await sessions.issue("u1", "f1")

    with pytest.raises(SessionExpired):
        await sessions.rotate(first)
    with pytest.raises(SessionExpired):
        await sessions.rotate(second)


async def test_the_raw_refresh_token_is_never_stored() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    raw = await RefreshSessions(redis, ttl_seconds=600).issue("u1", "f1")

    for key in await redis.keys("*"):
        assert raw not in key
        assert raw not in json.dumps(await redis.hgetall(key))


async def test_rate_limits_are_shared_across_app_instances(make_client: MakeClient) -> None:
    shared = FakeAsyncRedis(decode_responses=True)
    first = make_client(redis=shared, auth_rate_limit=2)
    second = make_client(redis=shared, auth_rate_limit=2)
    login = {"email": "x@example.com", "password": "wrong-password-1"}
    async with first as a:
        await a.post("/api/auth/login", json=login)
        await a.post("/api/auth/login", json=login)
    async with second as b:
        response = await b.post("/api/auth/login", json=login)

    assert response.status_code == 429
