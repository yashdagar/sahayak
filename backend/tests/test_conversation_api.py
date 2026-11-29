"""Conversation routes on the tool pipeline: ported from tests/test_dialog.py, plus checkpoints."""

import re
from collections.abc import AsyncIterator

import httpx
import pytest
from sqlalchemy import select

from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from sahayak.agents.session import Stored
from sahayak.dialog.models import Conversation
from sahayak.forms.models import Application
from sahayak.people.models import PersonRow
from tests.conftest import ClientContext, MakeClient, bearer, new_conversation
from tests.flow import KAMLA_NAME, NO, YES, facts
from tests.scripted import ScriptedModel, tool_call

TWELVE_DIGITS = re.compile(r"\d(?:[\s-]?\d){11}")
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


async def test_starting_a_conversation_returns_the_greeting_as_event_one(
    client: httpx.AsyncClient,
) -> None:
    response = await client.post("/api/conversations", headers=await bearer(client))

    body = response.json()
    assert response.status_code == 201
    assert body["events"][0]["seq"] == 1
    assert body["events"][0]["type"] == "agent.speaking"
    assert body["events"][0]["payload"]["expects"] == "yes_no"
    assert body["conversation"]["phase"] == "asking"
    assert body["conversation"]["state"] == "subject.confirm_self"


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


async def test_turns_append_numbered_events_and_persist_the_profile(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME, YES, OPENING, YES]

    responses = [await say(client, cid, headers) for _ in range(5)]

    seqs = [e["seq"] for r in responses for e in r.json()["events"]]
    assert seqs == list(range(2, 2 + len(seqs)))
    profile = responses[-1].json()["conversation"]["profile"]
    assert profile["marital_status"] == "widow"
    assert profile["name"] == {"hi": "कमला देवी", "en": "Kamla Devi"}


async def test_the_model_is_told_which_question_is_being_answered(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME]

    await say(client, cid, headers)
    await say(client, cid, headers, "kamla")

    first, second = model.calls[0][0].content, model.calls[1][0].content
    assert "You asked whether the user came for themselves." in first
    assert "WAITING FOR: yes_no" in first
    assert "You asked for the user's own name." in second
    assert "full_name_hi" in second


async def test_the_session_is_checkpointed_after_every_turn(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME]

    await say(client, cid, headers)
    after_one, _ = await stored(ctx, cid)
    await say(client, cid, headers)
    after_two, conversation = await stored(ctx, cid)

    assert after_one.state == "subject.new"
    assert (
        after_two.state == "subject.new"
        and after_two.session.pending["full_name_en"] == "Kamla Devi"
    )
    assert after_two.memory["llm_tokens"] > after_one.memory["llm_tokens"] > 0
    assert conversation.subject_person_id is None


async def test_the_conversation_remembers_its_subject_person(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies += [YES, KAMLA_NAME, YES]
    for _ in range(3):
        await say(client, cid, headers)

    state, conversation = await stored(ctx, cid)
    async with ctx.app.state.db.sessions() as session:
        me = await session.scalar(select(PersonRow).where(PersonRow.is_self.is_(True)))
    assert me is not None
    assert conversation.subject_person_id == me.id
    assert (me.display_name_hi, me.display_name_en) == ("कमला देवी", "Kamla Devi")
    assert state.state == "welcome.greet"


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


async def test_an_empty_turn_asks_again_and_an_oversized_one_is_rejected(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    empty = await say(client, cid, headers, "")
    huge = await say(client, cid, headers, "a" * 1001)

    assert empty.status_code == 200
    assert empty.json()["events"][0]["type"] == "agent.reask"
    assert model.calls == []
    assert huge.status_code == 422


async def test_low_speech_confidence_asks_again_without_the_model(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    response = await say(client, cid, headers, "haan", stt_confidence=0.4)

    assert response.json()["events"][0]["payload"]["reason"] == "low_confidence"
    assert model.calls == []


async def test_provider_switches_are_stored_as_conversation_events(make_client: MakeClient) -> None:
    chain = ProviderChain(
        [ScriptedModel(RateLimited("groq", 30), name="groq"), ScriptedModel(YES, name="gemini")]
    )
    async with make_client(model=chain) as client:
        headers = await bearer(client)
        cid = await new_conversation(client, headers)
        await say(client, cid, headers)
        replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)

    switched = [e for e in replay.json()["events"] if e["type"] == "llm.provider_switched"]
    assert switched[0]["payload"] == {"from": "groq", "to": "gemini"}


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
    assert not TWELVE_DIGITS.search(state.model_dump_json())
    assert not TWELVE_DIGITS.search(" ".join(m.content for c in model.calls for m in c))


async def test_replay_returns_only_events_after_the_given_seq(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    model.replies.append(YES)
    await say(client, cid, headers)

    everything = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    missed = await client.get(f"/api/conversations/{cid}/events?after=1", headers=headers)

    all_seqs = [e["seq"] for e in everything.json()["events"]]
    assert all_seqs[0] == 1
    assert [e["seq"] for e in missed.json()["events"]] == all_seqs[1:]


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


async def test_a_conversation_from_the_old_engine_reads_as_finished(
    scripted: tuple[httpx.AsyncClient, ScriptedModel, ClientContext],
) -> None:
    client, model, ctx = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    async with ctx.app.state.db.sessions() as session:
        conversation = await session.get(Conversation, cid)
        assert conversation is not None
        conversation.state = {"phase": "asking", "profile": {}, "asking": "name"}
        await session.commit()

    turn = await say(client, cid, headers)

    assert turn.status_code == 200
    assert turn.json()["conversation"]["phase"] == "done"
    assert turn.json()["events"][-1]["payload"]["kind"] == "finished"
    assert model.calls == []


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
