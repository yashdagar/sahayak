from datetime import UTC, date, datetime
from typing import Any

import httpx
import pytest

from sahayak.dialog.models import Conversation
from sahayak.eligibility.engine import catalog_key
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
    "social_category": "obc",
    "husband_name_hi": "राम प्रसाद",
    "husband_death_date": "2024-06-01",
    "district": "Barabanki",
    "tehsil": "Fatehpur",
    "village": "Rampur",
    "bank_name": "State Bank of India",
    "bank_account_number": "123456789012",
    "ifsc": "sbin0001234",
    "mobile": "+91 98765 43210",
}
NAMES = {"full_name_hi": "कमला देवी", "full_name_en": "Kamla Devi"}


def opened() -> ApplicationState:
    facts = {catalog_key(k): v for k, v in KAMLA.items()} | NAMES
    state, _ = flow.open_application("up_widow_pension", facts)
    return state


def ready() -> ApplicationState:
    state, _ = flow.set_values(opened(), DETAILS, TODAY)
    return state


def test_aadhaar_is_never_collected_and_is_left_for_the_portal() -> None:
    state = opened()

    aadhaar = next(f for f in flow.snapshot(state)["fields"] if f["id"] == "aadhaar_number")
    assert aadhaar["at_portal"] is True
    assert "aadhaar_number" not in flow.missing(state)
    with pytest.raises(FlowError):
        flow.set_values(state, {"aadhaar_number": "123412341234"}, TODAY)


def test_sensitive_values_are_masked_everywhere_they_are_shown() -> None:
    fields = {f["id"]: f for f in flow.snapshot(ready())["fields"]}

    assert fields["bank_account_number"]["value"] == "XXXXXXXX9012"
    assert fields["mobile"]["value"] == "XXXXXX3210"


def test_an_application_with_details_missing_cannot_be_submitted() -> None:
    with pytest.raises(FlowError):
        flow.consent(opened(), True, NOW)


def test_an_application_saved_while_waiting_for_an_otp_comes_back_for_review() -> None:
    saved = ready().model_dump(mode="json") | {"status": "otp_sent", "otp": {"code_hash": "x"}}

    assert ApplicationState.model_validate(saved).status == Status.review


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
        done = await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
        replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    finally:
        await ctx.__aexit__()

    assert filled.json()["application"]["status"] == "review"
    assert done.json()["application"]["status"] == "submitted"
    assert done.json()["application"]["reference"]
    assert "form.submitted" in [e["type"] for e in replay.json()["events"]]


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


async def test_people_see_only_their_own_applications(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await started(make_client)
    base = f"/api/conversations/{cid}/application"
    try:
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
        mine = (await client.get("/api/applications", headers=headers)).json()
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        theirs = await client.get("/api/applications", headers={"Authorization": f"Bearer {other}"})
        peek = await client.get(
            f"/api/applications/{mine[0]['id']}", headers={"Authorization": f"Bearer {other}"}
        )
    finally:
        await ctx.__aexit__()

    assert [(a["scheme_id"], a["status"]) for a in mine] == [("up_widow_pension", "submitted")]
    assert mine[0]["reference"]
    assert theirs.json() == []
    assert peek.status_code == 404
