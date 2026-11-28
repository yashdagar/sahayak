from typing import Any

import httpx

from sahayak.dialog.engine import DialogState, Event, Kind, Phase, start, step
from tests.conftest import signup


def said(events: list[Event]) -> list[dict[str, Any]]:
    return [e.payload for e in events if e.type == "agent.speaking"]


def last_said(events: list[Event]) -> dict[str, Any]:
    return said(events)[-1]


def talk(*lines: str) -> tuple[DialogState, list[Event]]:
    state, events = start()
    for line in lines:
        state, events = step(state, line)
    return state, events


KAMLA = (
    "Mere pati 2 saal pehle guzar gaye, koi pension nahi milti",
    "haan",
    "64 saal",
    "haan",
    "gaon mein",
    "haan",
    "mahine ke 3000",
    "haan",
    "zameen nahi hai",
    "haan",
)


def test_the_conversation_opens_with_a_greeting_in_hindi_and_english() -> None:
    _, events = start()

    greeting = last_said(events)
    assert greeting["kind"] == Kind.greeting
    assert "सहायक" in greeting["hi"]
    assert "Sahayak" in greeting["en"]


def test_every_fact_is_read_back_before_it_is_used() -> None:
    state, events = talk("main 64 saal ki hoon")

    assert state.phase == Phase.readback
    assert state.profile.age is None
    assert last_said(events)["hi"] == "मैंने समझा: आपकी उम्र 64 साल है और आप महिला हैं। क्या यह सही है?"


def test_yes_confirms_the_facts_and_moves_to_the_next_question() -> None:
    state, events = talk("main 64 saal ki hoon", "haan")

    assert state.profile.age == 64
    assert last_said(events)["kind"] == Kind.question


def test_no_drops_the_facts_and_asks_again() -> None:
    state, events = talk("main 64 saal ki hoon", "nahi")

    assert state.profile.age is None
    assert state.pending == {}
    assert last_said(events)["field"] == "age"


def test_a_correction_in_the_same_breath_replaces_the_wrong_fact() -> None:
    state, events = talk("64 saal", "nahi, 62 saal")

    assert state.pending["age"] == 62
    assert "62" in last_said(events)["hi"]


def test_questions_skip_what_the_user_already_said() -> None:
    _, events = talk(KAMLA[0], "haan")

    assert last_said(events)["field"] == "age"


def test_a_man_is_never_asked_about_a_husband() -> None:
    _, events = talk("main 66 saal ka hoon", "haan")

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
    state, events = talk(*KAMLA[:8], "pata nahi")

    assert state.unknown == ["owns_cultivable_land"]
    assert "खतौनी" in last_said(events)["hi"]
    assert last_said(events)["field"] == "income_tax_payer"


def test_an_unknown_fact_shows_up_as_missing_proof_in_the_result() -> None:
    _, events = talk(*KAMLA[:8], "pata nahi", "nahi", "haan", "nahi", "haan")

    result = next(e for e in events if e.type == "eligibility.result")
    pm_kisan = next(r for r in result.payload["results"] if r["scheme_id"] == "pm_kisan")
    assert pm_kisan["status"] == "missing_proof"


def test_gibberish_is_met_with_an_apology_and_the_same_question() -> None:
    state, events = talk(KAMLA[0], "haan", "asdf qwer")

    assert last_said(events)["kind"] == Kind.clarify
    assert state.asking == "age"


def test_a_second_miss_adds_an_example_answer() -> None:
    _, events = talk(KAMLA[0], "haan", "asdf", "qwer")

    assert "जैसे बोलिए" in last_said(events)["hi"]


def test_an_unclear_reply_to_a_readback_asks_for_yes_or_no() -> None:
    state, events = talk("64 saal", "asdf")

    assert state.phase == Phase.readback
    assert "हाँ या नहीं" in last_said(events)["hi"]


def test_ruko_pauses_and_aage_repeats_the_question() -> None:
    paused, paused_events = talk(KAMLA[0], "haan", "ruko")
    resumed, resumed_events = step(paused, "aage")

    assert paused.phase == Phase.paused
    assert last_said(paused_events)["kind"] == Kind.paused
    assert resumed.phase == Phase.asking
    assert last_said(resumed_events)["hi"] == "आपकी उम्र कितनी है?"


def test_an_answer_while_paused_resumes_and_is_used() -> None:
    paused, _ = talk(KAMLA[0], "haan", "ruko")
    state, _ = step(paused, "64 saal")

    assert state.pending == {"age": 64}


def test_band_karo_cancels_and_later_turns_change_nothing() -> None:
    cancelled, _ = talk(KAMLA[0], "band karo")
    after, events = step(cancelled, "64 saal")

    assert after.phase == Phase.cancelled
    assert after.pending == cancelled.pending
    assert last_said(events)["kind"] == Kind.finished


def test_a_young_married_man_gets_a_clear_no_without_needless_questions() -> None:
    _, events = talk(
        "main 30 saal ka hoon, shaadi shuda, shahar mein rehta hoon",
        "haan",
        "nahi",
        "haan",
    )

    result = last_said(events)
    assert result["kind"] == Kind.result
    assert "योग्य नहीं" in result["hi"]


def test_only_questions_that_can_change_the_answer_are_asked() -> None:
    state, _ = start()
    asked = []
    for line in ("main 30 saal ka hoon, shahar mein rehta hoon", "haan", "nahi", "haan"):
        state, events = step(state, line)
        asked += [p.get("field") for p in said(events) if p["kind"] == Kind.question]

    assert asked == ["owns_cultivable_land"]


def test_state_survives_a_json_round_trip() -> None:
    state, _ = talk(KAMLA[0])

    restored = DialogState.model_validate(state.model_dump(mode="json"))
    after, _ = step(restored, "haan")

    assert after.profile.marital_status == "widow"


async def bearer(client: httpx.AsyncClient, email: str = "kamla@example.com") -> dict[str, str]:
    token = (await signup(client, email=email)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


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


async def test_turns_append_numbered_events_and_persist_the_profile(
    client: httpx.AsyncClient,
) -> None:
    headers = await bearer(client)
    conversation = (await client.post("/api/conversations", headers=headers)).json()
    cid = conversation["conversation"]["id"]

    first = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": KAMLA[0]}, headers=headers
    )
    second = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=headers
    )

    seqs = [e["seq"] for e in first.json()["events"] + second.json()["events"]]
    assert seqs == list(range(2, 2 + len(seqs)))
    assert second.json()["conversation"]["profile"]["marital_status"] == "widow"


async def test_replay_returns_only_events_after_the_given_seq(client: httpx.AsyncClient) -> None:
    headers = await bearer(client)
    cid = (await client.post("/api/conversations", headers=headers)).json()["conversation"]["id"]
    await client.post(f"/api/conversations/{cid}/turns", json={"text": KAMLA[0]}, headers=headers)

    everything = await client.get(f"/api/conversations/{cid}/events", headers=headers)
    missed = await client.get(f"/api/conversations/{cid}/events?after=1", headers=headers)

    all_seqs = [e["seq"] for e in everything.json()["events"]]
    assert all_seqs[0] == 1
    assert [e["seq"] for e in missed.json()["events"]] == all_seqs[1:]


async def test_another_users_conversation_is_not_found(client: httpx.AsyncClient) -> None:
    owner = await bearer(client)
    cid = (await client.post("/api/conversations", headers=owner)).json()["conversation"]["id"]
    stranger = await bearer(client, email="other@example.com")

    turn = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "haan"}, headers=stranger
    )
    replay = await client.get(f"/api/conversations/{cid}/events", headers=stranger)

    assert turn.status_code == 404
    assert replay.status_code == 404


async def test_empty_and_oversized_turns_are_rejected(client: httpx.AsyncClient) -> None:
    headers = await bearer(client)
    cid = (await client.post("/api/conversations", headers=headers)).json()["conversation"]["id"]

    empty = await client.post(f"/api/conversations/{cid}/turns", json={"text": ""}, headers=headers)
    huge = await client.post(
        f"/api/conversations/{cid}/turns", json={"text": "a" * 1001}, headers=headers
    )

    assert empty.status_code == 422
    assert huge.status_code == 422
