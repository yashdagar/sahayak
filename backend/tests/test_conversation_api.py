"""Conversation routes on the tool pipeline: ported from tests/test_dialog.py, plus checkpoints."""

import re
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy import select

from sahayak.agents.session import Stored
from sahayak.dialog.models import Conversation
from sahayak.forms.models import Application
from tests.conftest import ClientContext, MakeClient, bearer, new_conversation
from tests.flow import KAMLA_NAME, NO, YES, facts
from tests.scripted import ScriptedModel, tool_call

TWELVE_DIGITS = re.compile(r"\d(?:[\s-]?\d){11}")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
OPENING = facts(marital_status="widow", gender="female", other_pension=False)


@pytest.fixture
async def scripted(
    make_client: MakeClient,
) -> AsyncIterator[tuple[httpx.AsyncClient, ScriptedModel, ClientContext]]:
    model = ScriptedModel()
    ctx = make_client(model=model)
    client = await ctx.__aenter__()
    try:
        yield client, model, ctx
    finally:
        await ctx.__aexit__()


async def say(
    client: httpx.AsyncClient,
    cid: str,
    headers: dict[str, str],
    text: str = "haan",
    **extra: object,
) -> httpx.Response:
    return await client.post(
        f"/api/conversations/{cid}/turns", json={"text": text, **extra}, headers=headers
    )


async def stored(ctx: ClientContext, cid: str) -> tuple[Stored, Conversation]:
    async with ctx.app.state.db.sessions() as session:
        conversation = await session.get(Conversation, cid)
        assert conversation is not None
        return Stored.load(conversation.state), conversation


async def test_conversations_require_sign_in(client: httpx.AsyncClient) -> None:
    assert (await client.post("/api/conversations")).status_code == 401


async def test_an_unconfirmed_fact_never_lets_an_application_start(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME, YES, facts(marital_status="widow", gender="female", age=64)]
    for _ in range(4):
        await say(client, cid, headers)

    started = await client.post(
        f"/api/conversations/{cid}/application",
        json={"scheme_id": "up_widow_pension"},
        headers=headers,
    )
    assert started.status_code == 409


async def test_a_spoken_aadhaar_never_reaches_stored_events_or_state(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME, NO]

    await say(client, cid, headers, "haan, aadhaar 2345 6789 0123")
    await say(client, cid, headers, "kamla devi, ९८७६ ५४३२ १०९८")
    await say(client, cid, headers, "nahi")
    replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    state, _ = await stored(ctx, cid)

    assert not TWELVE_DIGITS.search(str([e["payload"] for e in replay.json()["events"]]))
    assert not TWELVE_DIGITS.search(UUID.sub("", state.model_dump_json()))
    assert not TWELVE_DIGITS.search(" ".join(m.content for c in model.calls for m in c))


async def test_another_users_conversation_is_not_found(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, _, _ = scripted
    owner = await bearer(client)
    cid = await new_conversation(client, owner)
    stranger = await bearer(client, email="other@example.com")

    turn = await say(client, cid, stranger)
    replay = await client.get(f"/api/conversations/{cid}/events", headers=stranger)

    assert turn.status_code == 404
    assert replay.status_code == 404


PLAN_TO_FORM = [
    YES,
    KAMLA_NAME,
    YES,
    OPENING,
    YES,
    facts(age=64),
    YES,
    facts(area_type="rural"),
    YES,
    facts(annual_income=30_000),
    YES,
    tool_call("choose_scheme", ordinal=0),
    YES,
    YES,
]
PLAN_TEXTS = (
    ["haan", "mera naam Kamla Devi hai"] + ["haan"] * 9 + ["aap hi batao", "haan", "haan, hai"]
)


async def test_the_plan_opens_the_application_on_the_same_path_as_the_route(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += PLAN_TO_FORM
    turns = [await say(client, cid, headers, text) for text in PLAN_TEXTS]

    last = turns[-1].json()
    types = [e["type"] for e in last["events"]]
    assert "form.opened" in types
    assert last["conversation"]["state"] == "form.ask"
    async with ctx.app.state.db.sessions() as session:
        rows = (await session.scalars(select(Application))).all()
    assert [(r.conversation_id, r.scheme_id) for r in rows] == [(cid, "up_old_age_pension")]
    again = await client.post(
        f"/api/conversations/{cid}/application",
        json={"scheme_id": "up_old_age_pension"},
        headers=headers,
    )
    assert again.status_code == 409
    assert again.json()["detail"] == "An application is already open."
    current = await client.get("/api/conversations/current", headers=headers)
    assert current.json()["application"]["scheme_id"] == "up_old_age_pension"


async def test_without_a_language_model_a_turn_says_the_key_is_not_set_and_changes_nothing(
    client: httpx.AsyncClient,
) -> None:
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    turn = await say(client, cid, headers, "main 64 saal ki hoon")
    replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)

    assert turn.status_code == 503
    assert turn.json()["code"] == "understanding_unavailable"
    assert "LLM key not set" in turn.json()["detail"]
    assert [e["seq"] for e in replay.json()["events"]] == [1]


async def test_a_spoken_form_is_submitted_on_the_consent_route_path(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += PLAN_TO_FORM
    for text in PLAN_TEXTS:
        await say(client, cid, headers, text)
    model.replies += [
        facts(father_name_hi="रामलाल"),
        YES,
        facts(village="रामपुर", tehsil="फतेहपुर", district="बाराबंकी"),
        YES,
        facts(bank_name="SBI"),
        YES,
    ]
    for text in ["ramlal", "haan", "rampur", "haan", "SBI", "haan"]:
        await say(client, cid, headers, text)
    model.replies += [YES] * 3
    for text in ["SBIN0001234", "haan", "31415926535", "haan", "9876543210", "haan"]:
        await say(client, cid, headers, text)
    model.replies += [YES] * 6
    turns = [await say(client, cid, headers, "haan") for _ in range(6)]

    last = turns[-1].json()
    assert last["conversation"]["state"] == "submit.done"
    assert "form.submitted" in [e["type"] for e in last["events"]]
    async with ctx.app.state.db.sessions() as session:
        row = (await session.scalars(select(Application))).one()
    assert row.status == "submitted"
    assert row.state["values"]["bank_account_number"] == "31415926535"
    assert row.state["declaration"]["sha256"] and row.state["consent"]["form_hash"]
    replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    assert "31415926535" not in replay.text
    again = await client.post(
        f"/api/conversations/{cid}/application/consent", json={"agree": True}, headers=headers
    )
    assert again.status_code == 404


async def test_an_open_application_saved_in_the_old_format_does_not_break_a_turn(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += PLAN_TO_FORM[:-1]
    for text in PLAN_TEXTS[:-1]:
        await say(client, cid, headers, text)
    legacy = {
        "scheme_id": "up_old_age_pension",
        "status": "review",
        "values": {"applicant_name": "Kamla Devi", "account_number": "123456789012"},
    }
    async with ctx.app.state.db.sessions() as session:
        conversation = await session.get(Conversation, cid)
        assert conversation is not None
        session.add(
            Application(
                user_id=conversation.user_id,
                conversation_id=cid,
                scheme_id="up_old_age_pension",
                status="review",
                state=legacy,
            )
        )
        await session.commit()
    model.replies.append(YES)
    turn = await say(client, cid, headers, "haan, hai")
    current = await client.get("/api/conversations/current", headers=headers)

    assert turn.status_code == 200
    assert turn.json()["conversation"]["state"] == "form.ask"
    assert current.json()["application"]["fields"][0]["id"] == "full_name_hi"
