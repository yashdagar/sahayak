from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx
import pytest

from sahayak.dialog.models import Conversation
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError, Status
from tests.conftest import (
    ClientContext,
    MakeClient,
    bearer,
    finished_with,
    new_conversation,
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


def test_opening_prefills_what_the_conversation_already_confirmed() -> None:
    state, events = flow.open_application("up_widow_pension", KAMLA, "Kamla Devi")

    filled = [e.payload["field"] for e in events if e.type == "form.field_filled"]
    assert filled == ["applicant_name", "gender", "age", "area", "annual_income"]
    assert state.status == Status.collecting
    assert "husband_name" in flow.missing(state)


def test_aadhaar_is_never_collected_and_is_left_for_the_portal() -> None:
    state = opened()

    aadhaar = next(f for f in flow.snapshot(state)["fields"] if f["id"] == "aadhaar")
    assert aadhaar["at_portal"] is True
    assert "aadhaar" not in flow.missing(state)
    with pytest.raises(FlowError):
        flow.set_values(state, {"aadhaar": "123412341234"}, TODAY)


def test_each_new_value_emits_one_fill_event_in_form_order() -> None:
    _, events = flow.set_values(opened(), {"district": "Barabanki", "category": "obc"}, TODAY)

    fills = [e.payload for e in events if e.type == "form.field_filled"]
    assert [f["field"] for f in fills] == ["district", "category"]
    assert all(isinstance(f["index"], int) for f in fills)


def test_the_last_missing_value_makes_the_form_ready_for_consent() -> None:
    state, events = flow.set_values(opened(), DETAILS, TODAY)

    assert state.status == Status.review
    assert types(events)[-1] == "form.ready_for_consent"


def test_values_are_cleaned_before_they_are_stored() -> None:
    state = ready()

    assert state.values["mobile"] == "9876543210"
    assert state.values["ifsc"] == "SBIN0001234"


def test_sensitive_values_are_masked_everywhere_they_are_shown() -> None:
    fields = {f["id"]: f for f in flow.snapshot(ready())["fields"]}

    assert fields["account_number"]["value"] == "XXXXXXXX9012"
    assert fields["mobile"]["value"] == "XXXXXX3210"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("mobile", "12345"),
        ("mobile", "5876543210"),
        ("ifsc", "SBIN1234567"),
        ("account_number", "12ab"),
        ("husband_death_date", "2030-01-01"),
        ("husband_death_date", "kal"),
        ("category", "rich"),
        ("district", "   "),
    ],
)
def test_bad_values_are_rejected_with_a_hindi_message(field: str, value: str) -> None:
    with pytest.raises(FlowError) as error:
        flow.set_values(opened(), {field: value}, TODAY)

    assert error.value.field == field
    assert error.value.hi


def test_changing_a_value_during_review_goes_back_to_collecting_then_ready() -> None:
    state, events = flow.set_values(ready(), {"village": "Shivpur"}, TODAY)

    assert state.status == Status.review
    assert types(events) == ["form.field_filled", "form.ready_for_consent"]


def test_consent_is_needed_before_any_code_is_sent() -> None:
    with pytest.raises(FlowError):
        flow.consent(opened(), True, NOW)


def test_saying_no_keeps_the_form_in_review_and_sends_nothing() -> None:
    state, events = flow.consent(ready(), False, NOW)

    assert state.status == Status.review
    assert state.otp is None
    assert types(events) == ["form.consent_declined"]


def test_consent_sends_a_code_to_the_masked_mobile() -> None:
    state, events = flow.consent(ready(), True, NOW, make_code=lambda: "123456")

    request = events[-1].payload
    assert state.status == Status.otp_sent
    assert request["to"] == "XXXXXX3210"
    assert request["expires_in"] == 300
    assert request["resend_after"] == 30


def test_the_code_itself_is_never_stored() -> None:
    state = otp_sent("908172")

    assert "908172" not in state.model_dump_json()


def test_the_right_code_submits_with_a_reference() -> None:
    state, events = flow.verify_otp(otp_sent(), "123456", NOW, make_reference=lambda: "000042")

    assert state.status == Status.submitted
    assert state.reference == "SHY-261128-000042"
    assert types(events) == ["otp.verified", "form.submitted"]
    assert events[-1].payload["simulated"] is True


def test_a_wrong_code_says_how_many_tries_are_left() -> None:
    state, events = flow.verify_otp(otp_sent(), "000000", NOW)

    assert events[0].payload == {"attempts_left": 2}
    assert state.status == Status.otp_sent


def test_three_wrong_codes_lock_the_otp() -> None:
    state = otp_sent()
    for _ in range(3):
        state, events = flow.verify_otp(state, "000000", NOW)

    assert state.status == Status.locked
    assert types(events) == ["otp.locked"]


def test_after_a_lock_consenting_again_sends_a_fresh_code() -> None:
    state = otp_sent()
    for _ in range(3):
        state, _ = flow.verify_otp(state, "000000", NOW)

    state, _ = flow.consent(state, True, NOW, make_code=lambda: "654321")
    state, _ = flow.verify_otp(state, "654321", NOW)

    assert state.status == Status.submitted


def test_an_expired_code_is_refused_even_if_correct() -> None:
    state, events = flow.verify_otp(otp_sent(), "123456", NOW + timedelta(minutes=5))

    assert types(events) == ["otp.expired"]
    assert state.status == Status.otp_sent


def test_resend_waits_thirty_seconds() -> None:
    with pytest.raises(FlowError) as error:
        flow.resend_otp(otp_sent(), NOW + timedelta(seconds=10))

    assert error.value.status == 429


def test_resend_replaces_the_old_code() -> None:
    state, _ = flow.resend_otp(otp_sent("111111"), NOW + timedelta(seconds=31), lambda: "222222")

    old, _ = flow.verify_otp(state, "111111", NOW + timedelta(seconds=32))
    assert old.status == Status.otp_sent
    new, _ = flow.verify_otp(state, "222222", NOW + timedelta(seconds=32))
    assert new.status == Status.submitted


def test_the_code_can_be_sent_at_most_three_times() -> None:
    state = otp_sent()
    later = NOW
    for _ in range(2):
        later += timedelta(seconds=31)
        state, _ = flow.resend_otp(state, later)

    with pytest.raises(FlowError):
        flow.resend_otp(state, later + timedelta(seconds=31))


def test_a_submitted_application_cannot_be_cancelled() -> None:
    state, _ = flow.verify_otp(otp_sent(), "123456", NOW)

    with pytest.raises(FlowError):
        flow.cancel(state)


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


async def test_a_bad_value_over_the_api_names_the_field(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await started(make_client)
    base = f"/api/conversations/{cid}/application"
    try:
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        response = await client.put(
            f"{base}/values", json={"values": {"mobile": "123"}}, headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 422
    assert response.json()["field"] == "mobile"


async def test_production_without_an_sms_key_says_the_key_is_not_set(
    make_client: MakeClient,
) -> None:
    ctx = make_client(environment="production")
    client = await ctx.__aenter__()
    try:
        ctx.app.state.clock = lambda: NOW
        token = (await signup(client)).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        cid = (await client.post("/api/conversations", headers=headers)).json()["conversation"][
            "id"
        ]
        async with ctx.app.state.db.sessions() as session:
            conversation = await session.get(Conversation, cid)
            assert conversation is not None
            conversation.state = finished_with(KAMLA)
            await session.commit()
        base = f"/api/conversations/{cid}/application"
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        consent = await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
    finally:
        await ctx.__aexit__()

    assert consent.status_code == 503
    assert "SMS key not set" in consent.json()["detail"]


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


async def test_a_hosted_demo_can_show_the_code_without_an_sms_key(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await started(make_client, environment="production", demo_otp=True)
    base = f"/api/conversations/{cid}/application"
    try:
        await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
        await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
        consent = await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
        config = await client.get("/api/config")
    finally:
        await ctx.__aexit__()

    assert consent.status_code == 200
    assert consent.json()["demo_code"]
    assert config.json()["features"]["demo_otp"] is True


async def test_the_income_certificate_opens_without_an_eligibility_check(
    make_client: MakeClient,
) -> None:
    async with make_client() as client:
        headers = await bearer(client)
        cid = await new_conversation(client, headers)
        started = await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_income_certificate"},
            headers=headers,
        )

    assert started.status_code == 201
    application = started.json()["application"]
    assert application["scheme_id"] == "up_income_certificate"
    assert "certificate_purpose" in application["missing"]
