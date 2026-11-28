from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest

from sahayak.dialog.engine import DialogState, Event, Kind, Phase, start, step
from sahayak.dialog.understanding import Command, Extraction, Reply
from tests.conftest import MakeClient, signup
from tests.scripted import KAMLA_NAME, NO, NOTHING, YES, ScriptedUnderstander, meaning


def said(events: list[Event]) -> list[dict[str, Any]]:
    return [e.payload for e in events if e.type == "agent.speaking"]


def last_said(events: list[Event]) -> dict[str, Any]:
    return said(events)[-1]


def named() -> DialogState:
    state, _ = start()
    for line in (KAMLA_NAME, YES):
        state, _ = step(state, line)
    return state


def talk(*lines: Extraction) -> tuple[DialogState, list[Event]]:
    state, events = named(), list[Event]()
    for line in lines:
        state, events = step(state, line)
    return state, events


def from_start(*lines: Extraction) -> tuple[DialogState, list[Event]]:
    state, events = start()
    for line in lines:
        state, events = step(state, line)
    return state, events


OPENING = meaning(marital_status="widow", gender="female", other_pension=False)
KAMLA = (
    OPENING,
    YES,
    meaning(age=64),
    YES,
    meaning(area="rural"),
    YES,
    meaning(annual_income=36_000),
    YES,
    meaning(owns_cultivable_land=False),
    YES,
)
AGE_64_WOMAN = meaning(age=64, gender="female")
DONT_KNOW_LAND = meaning(unknown=("owns_cultivable_land",))


def test_the_greeting_ends_with_a_question_in_both_languages() -> None:
    _, events = start()

    greeting = last_said(events)
    assert greeting["hi"].rstrip().endswith("?")
    assert greeting["en"].rstrip().endswith("?")


def test_the_conversation_opens_with_a_greeting_in_hindi_and_english() -> None:
    _, events = start()

    greeting = last_said(events)
    assert greeting["kind"] == Kind.greeting
    assert "सहायक" in greeting["hi"]
    assert "Sahayak" in greeting["en"]


def test_every_fact_is_read_back_before_it_is_used() -> None:
    state, events = talk(AGE_64_WOMAN)

    assert state.phase == Phase.readback
    assert state.profile.age is None
    assert last_said(events)["hi"] == "मैंने समझा: आपकी उम्र 64 साल है और आप महिला हैं। क्या यह सही है?"


def test_yes_confirms_the_facts_and_moves_to_the_next_question() -> None:
    state, events = talk(AGE_64_WOMAN, YES)

    assert state.profile.age == 64
    assert last_said(events)["kind"] == Kind.question


def test_no_drops_the_facts_and_asks_again() -> None:
    state, events = talk(AGE_64_WOMAN, NO)

    assert state.profile.age is None
    assert state.pending == {}
    assert last_said(events)["field"] == "age"


def test_a_correction_in_the_same_breath_replaces_the_wrong_fact() -> None:
    state, events = talk(meaning(age=64), meaning(reply=Reply.no, age=62))

    assert state.pending["age"] == 62
    assert "62" in last_said(events)["hi"]


def test_questions_skip_what_the_user_already_said() -> None:
    _, events = talk(OPENING, YES)

    assert last_said(events)["field"] == "age"


def test_a_man_is_never_asked_about_a_husband() -> None:
    _, events = talk(meaning(age=66, gender="male"), YES)

    asked = [p.get("field") for p in said(events)]
    assert "marital_status" not in asked


def test_kamla_qualifies_for_both_pensions_and_is_asked_to_choose() -> None:
    state, events = talk(*KAMLA)

    result = next(e for e in events if e.type == "eligibility.result")
    statuses = {r["scheme_id"]: r["status"] for r in result.payload["results"]}
    assert state.phase == Phase.done
    assert statuses["up_widow_pension"] == "eligible"
    assert statuses["up_old_age_pension"] == "eligible"
    assert statuses["pm_kisan"] == "not_eligible"
    assert "एक ही मिल सकती है" in last_said(events)["hi"]


def test_not_knowing_names_the_document_and_moves_on() -> None:
    state, events = talk(*KAMLA[:8], DONT_KNOW_LAND)

    assert state.unknown == ["owns_cultivable_land"]
    assert "खतौनी" in last_said(events)["hi"]
    assert last_said(events)["field"] == "income_tax_payer"


def test_an_unknown_fact_shows_up_as_missing_proof_in_the_result() -> None:
    _, events = talk(
        *KAMLA[:8],
        DONT_KNOW_LAND,
        meaning(income_tax_payer=False),
        YES,
        meaning(government_employee=False),
        YES,
    )

    result = next(e for e in events if e.type == "eligibility.result")
    pm_kisan = next(r for r in result.payload["results"] if r["scheme_id"] == "pm_kisan")
    assert pm_kisan["status"] == "missing_proof"


def test_gibberish_is_met_with_an_apology_and_the_same_question() -> None:
    state, events = talk(OPENING, YES, NOTHING)

    assert last_said(events)["kind"] == Kind.clarify
    assert state.asking == "age"


def test_a_second_miss_adds_an_example_answer() -> None:
    _, events = talk(OPENING, YES, NOTHING, NOTHING)

    assert "जैसे बोलिए" in last_said(events)["hi"]


def test_an_unclear_reply_to_a_readback_asks_for_yes_or_no() -> None:
    state, events = talk(meaning(age=64), NOTHING)

    assert state.phase == Phase.readback
    assert "हाँ या नहीं" in last_said(events)["hi"]


def test_ruko_pauses_and_aage_repeats_the_question() -> None:
    paused, paused_events = talk(OPENING, YES, meaning(command=Command.pause))
    resumed, resumed_events = step(paused, meaning(command=Command.resume))

    assert paused.phase == Phase.paused
    assert last_said(paused_events)["kind"] == Kind.paused
    assert resumed.phase == Phase.asking
    assert last_said(resumed_events)["hi"] == "आपकी उम्र कितनी है?"


def test_an_answer_while_paused_resumes_and_is_used() -> None:
    paused, _ = talk(OPENING, YES, meaning(command=Command.pause))
    state, _ = step(paused, meaning(age=64))

    assert state.pending == {"age": 64}


def test_band_karo_cancels_and_later_turns_change_nothing() -> None:
    cancelled, _ = talk(OPENING, meaning(command=Command.cancel))
    after, events = step(cancelled, meaning(age=64))

    assert after.phase == Phase.cancelled
    assert after.pending == cancelled.pending
    assert last_said(events)["kind"] == Kind.finished


def test_a_young_married_man_gets_a_clear_no_without_needless_questions() -> None:
    _, events = talk(
        meaning(age=30, gender="male", marital_status="married", area="urban"),
        YES,
        meaning(owns_cultivable_land=False),
        YES,
    )

    result = last_said(events)
    assert result["kind"] == Kind.result
    assert "योग्य नहीं" in result["hi"]


def test_only_questions_that_can_change_the_answer_are_asked() -> None:
    state = named()
    asked = []
    for line in (
        meaning(age=30, gender="male", area="urban"),
        YES,
        meaning(owns_cultivable_land=False),
        YES,
    ):
        state, events = step(state, line)
        asked += [p.get("field") for p in said(events) if p["kind"] == Kind.question]

    assert asked == ["owns_cultivable_land"]


def test_the_greeting_asks_for_the_name_first() -> None:
    state, events = start()

    assert state.asking == "name"
    assert last_said(events)["field"] == "name"
    assert last_said(events)["hi"].endswith("आपका नाम क्या है?")


def test_the_name_is_read_back_in_devanagari_and_latin_before_it_is_kept() -> None:
    state, events = from_start(KAMLA_NAME)

    assert state.phase == Phase.readback
    assert state.name is None
    assert last_said(events)["hi"] == "मैंने समझा: आपका नाम कमला देवी है। क्या यह सही है?"
    assert last_said(events)["en"] == "I understood: your name is Kamla Devi. Is that right?"


def test_yes_keeps_the_name_and_moves_to_the_facts() -> None:
    state, events = from_start(KAMLA_NAME, YES)

    assert state.name is not None
    assert state.name.en == "Kamla Devi"
    assert last_said(events)["field"] == "gender"


def test_a_wrong_name_is_asked_again_slowly() -> None:
    state, events = from_start(meaning(name=("कमल", "Kamal")), NO)

    assert state.name is None
    assert state.asking == "name"
    assert "धीरे-धीरे" in last_said(events)["hi"]


def test_a_second_wrong_name_asks_to_spell_it_or_type_it() -> None:
    _, events = from_start(meaning(name=("कमल", "Kamal")), NO, meaning(name=("कोमल", "Komal")), NO)

    assert "एक-एक अक्षर" in last_said(events)["hi"]
    assert "type it below" in last_said(events)["en"]


def test_a_corrected_name_in_the_same_breath_is_read_back_again() -> None:
    state, events = from_start(
        meaning(name=("कमल", "Kamal")), meaning(reply=Reply.no, name=("कमला", "Kamla"))
    )

    assert state.pending["name"] == {"hi": "कमला", "en": "Kamla"}
    assert "कमला" in last_said(events)["hi"]


def test_the_confirmed_name_is_part_of_the_profile_update() -> None:
    _, events = from_start(KAMLA_NAME, YES)

    update = next(e for e in reversed(events) if e.type == "profile.updated")
    assert update.payload["profile"]["name"] == {"hi": "कमला देवी", "en": "Kamla Devi"}


def test_repeating_the_confirmed_name_does_not_read_it_back_again() -> None:
    state, events = talk(meaning(name=("कमला देवी", "Kamla Devi"), age=64))

    assert state.pending == {"age": 64}
    assert "नाम" not in last_said(events)["hi"]


def test_repeating_a_confirmed_fact_is_not_asked_about_again() -> None:
    state, events = talk(meaning(age=64), YES, meaning(age=64))

    assert state.pending == {}
    assert last_said(events)["kind"] == Kind.clarify


def test_a_no_that_also_sounds_like_cancel_is_only_a_no() -> None:
    state, events = talk(meaning(age=64), meaning(reply=Reply.no, command=Command.cancel))

    assert state.phase == Phase.asking
    assert last_said(events)["field"] == "age"


def test_state_survives_a_json_round_trip() -> None:
    state, _ = talk(OPENING)

    restored = DialogState.model_validate(state.model_dump(mode="json"))
    after, _ = step(restored, YES)

    assert after.profile.marital_status == "widow"


async def bearer(client: httpx.AsyncClient, email: str = "kamla@example.com") -> dict[str, str]:
    token = (await signup(client, email=email)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def script() -> ScriptedUnderstander:
    return ScriptedUnderstander({"opening": OPENING, "haan": YES, "kamla": KAMLA_NAME})


@pytest.fixture
async def scripted(
    make_client: MakeClient,
) -> AsyncIterator[tuple[httpx.AsyncClient, ScriptedUnderstander]]:
    understander = script()
    async with make_client(understander=understander) as client:
        yield client, understander


async def new_conversation(client: httpx.AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/api/conversations", headers=headers)
    return str(response.json()["conversation"]["id"])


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
    assert body["conversation"]["phase"] == "asking"


async def test_without_a_language_model_a_turn_says_the_key_is_not_set_and_changes_nothing(
    client: httpx.AsyncClient,
) -> None:
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    turn = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "main 64 saal ki hoon"}, headers=headers
    )
    replay = await client.get(f"/api/conversations/{cid}/events", headers=headers)

    assert turn.status_code == 503
    assert "LLM key not set" in turn.json()["detail"]
    assert [e["seq"] for e in replay.json()["events"]] == [1]


async def test_turns_append_numbered_events_and_persist_the_profile(
    scripted: tuple[httpx.AsyncClient, ScriptedUnderstander],
) -> None:
    client, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    first = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "opening"}, headers=headers
    )
    second = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=headers
    )

    seqs = [e["seq"] for e in first.json()["events"] + second.json()["events"]]
    assert seqs == list(range(2, 2 + len(seqs)))
    assert second.json()["conversation"]["profile"]["marital_status"] == "widow"


async def test_the_understander_is_told_which_question_is_being_answered(
    scripted: tuple[httpx.AsyncClient, ScriptedUnderstander],
) -> None:
    client, understander = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    for text in ("kamla", "haan"):
        await client.post(f"/api/conversations/{cid}/turns", json={"text": text}, headers=headers)

    assert understander.views[0].expecting == "name"
    assert understander.views[1].phase == "readback"


async def test_replay_returns_only_events_after_the_given_seq(
    scripted: tuple[httpx.AsyncClient, ScriptedUnderstander],
) -> None:
    client, _ = scripted
    headers = await bearer(client)
    cid = await new_conversation(client, headers)
    await client.post(f"/api/conversations/{cid}/turns", json={"text": "opening"}, headers=headers)

    everything = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    missed = await client.get(f"/api/conversations/{cid}/events?after=1", headers=headers)

    all_seqs = [e["seq"] for e in everything.json()["events"]]
    assert all_seqs[0] == 1
    assert [e["seq"] for e in missed.json()["events"]] == all_seqs[1:]


async def test_another_users_conversation_is_not_found(
    scripted: tuple[httpx.AsyncClient, ScriptedUnderstander],
) -> None:
    client, _ = scripted
    owner = await bearer(client)
    cid = await new_conversation(client, owner)
    stranger = await bearer(client, email="other@example.com")

    turn = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=stranger
    )
    replay = await client.get(f"/api/conversations/{cid}/events", headers=stranger)

    assert turn.status_code == 404
    assert replay.status_code == 404


async def test_empty_and_oversized_turns_are_rejected(client: httpx.AsyncClient) -> None:
    headers = await bearer(client)
    cid = await new_conversation(client, headers)

    empty = await client.post(f"/api/conversations/{cid}/turns", json={"text": ""}, headers=headers)
    huge = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "a" * 1001}, headers=headers
    )

    assert empty.status_code == 422
    assert huge.status_code == 422
