from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest

from sahayak.dialog.models import Conversation
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError, Status
from tests.conftest import (
    ClientContext,
    MakeClient,
    finished_with,
    signup,
)

NOW = datetime(2026, 11, 28, 10, 0, tzinfo=UTC)
TODAY = date(2026, 11, 28)
KAMLA = {
    "age": 64,
    "gender": "female",
    "marital_status": "widow",
    "area": "rural",
    "annual_income": 36_000,
    "owns_cultivable_land": False,
    "other_pension": False,
    "income_tax_payer": False,
    "government_employee": False,
}
DETAILS = {
    "category": "obc",
    "husband_name": "Ram Prasad",
    "husband_death_date": "2024-06-01",
    "district": "Barabanki",
    "tehsil": "Fatehpur",
    "village": "Rampur",
    "bank_name": "State Bank of India",
    "account_number": "123456789012",
    "ifsc": "sbin0001234",
    "mobile": "+91 98765 43210",
}


def opened() -> ApplicationState:
    state, _ = flow.open_application("up_widow_pension", KAMLA, "Kamla Devi")
    return state


def ready() -> ApplicationState:
    state, _ = flow.set_values(opened(), DETAILS, TODAY)
    return state


def otp_sent(code: str = "123456") -> ApplicationState:
    state, _ = flow.consent(ready(), True, NOW, make_code=lambda: code)
    return state


def types(events: list[Any]) -> list[str]:
    return [e.type for e in events]


def test_aadhaar_is_never_collected_and_is_left_for_the_portal() -> None:
    state = opened()

    aadhaar = next(f for f in flow.snapshot(state)["fields"] if f["id"] == "aadhaar")
    assert aadhaar["at_portal"] is True
    assert "aadhaar" not in flow.missing(state)
    with pytest.raises(FlowError):
        flow.set_values(state, {"aadhaar": "123412341234"}, TODAY)


def test_sensitive_values_are_masked_everywhere_they_are_shown() -> None:
    fields = {f["id"]: f for f in flow.snapshot(ready())["fields"]}

    assert fields["account_number"]["value"] == "XXXXXXXX9012"
    assert fields["mobile"]["value"] == "XXXXXX3210"


def test_consent_is_needed_before_any_code_is_sent() -> None:
    with pytest.raises(FlowError):
        flow.consent(opened(), True, NOW)


def test_the_code_itself_is_never_stored() -> None:
    state = otp_sent("908172")

    assert "908172" not in state.model_dump_json()


def test_three_wrong_codes_lock_the_otp() -> None:
    state = otp_sent()
    for _ in range(3):
        state, events = flow.verify_otp(state, "000000", NOW)

    assert state.status == Status.locked
    assert types(events) == ["otp.locked"]


async def started(
    make_client: MakeClient, profile: dict[str, Any] = KAMLA, **overrides: Any
) -> tuple[ClientContext, httpx.AsyncClient, dict[str, str], str]:
    ctx = make_client(**overrides)
    client = await ctx.__aenter__()
    ctx.app.state.clock = lambda: NOW
    token = (await signup(client)).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    cid = (await client.post("/api/conversations", headers=headers)).json()["conversation"]["id"]
    async with ctx.app.state.db.sessions() as session:
        conversation = await session.get(Conversation, cid)
        assert conversation is not None
        conversation.state = finished_with(profile)
        await session.commit()
    return ctx, client, headers, cid


async def test_an_application_can_only_start_for_a_scheme_the_rules_allow(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        refused = await client.post(
            f"/api/conversations/{cid}/application", json={"scheme_id": "pm_kisan"}, headers=headers
        )
        allowed = await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_widow_pension"},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert refused.status_code == 409
    assert refused.json()["detail_hi"]
    assert allowed.status_code == 201
    assert allowed.json()["application"]["missing"]


async def test_full_application_over_the_api_ends_submitted(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await started(make_client)
    base = f"/api/conversations/{cid}/application"
    try:
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        filled = await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        consent = await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
        code = consent.json()["demo_code"]
        done = await client.post(f"{base}/otp", json={"code": code}, headers=headers)
        replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    finally:
        await ctx.__aexit__()

    assert filled.json()["application"]["status"] == "review"
    assert done.json()["application"]["status"] == "submitted"
    stored = replay.json()["events"]
    assert "form.submitted" in [e["type"] for e in stored]
    assert all(code not in str(e["payload"]) for e in stored)


async def test_another_users_application_is_not_found(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_widow_pension"},
            headers=headers,
        )
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        response = await client.get(
            f"/api/conversations/{cid}/application",
            headers={"Authorization": f"Bearer {other}"},
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404
