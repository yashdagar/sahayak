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


async def test_the_plan_opens_the_application_on_the_same_path_as_the_route(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [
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
    texts = ["haan"] * 11 + ["aap hi batao", "haan", "haan, hai"]
    turns = [await say(client, cid, headers, text) for text in texts]

    last = turns[-1].json()
    types = [e["type"] for e in last["events"]]
    assert "form.opened" in types
    assert last["conversation"]["state"] == "done"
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
