import json
import logging

import httpx
import pytest
from fakeredis import FakeAsyncRedis

from sahayak.auth.sessions import RefreshSessions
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


async def test_the_raw_refresh_token_is_never_stored() -> None:
    redis = FakeAsyncRedis(decode_responses=True)
    raw = await RefreshSessions(redis, ttl_seconds=600).issue("u1", "f1")

    for key in await redis.keys("*"):
        assert raw not in key
        assert raw not in json.dumps(await redis.hgetall(key))
