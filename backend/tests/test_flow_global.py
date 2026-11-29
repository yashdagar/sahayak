"""GLOBAL edge cases on the live states, and the PAUSED, HELP and cancel overlays."""

import re

from tests.flow import YES, Talk, facts, intent, named
from tests.scripted import tool_call

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")
OPENING = facts(marital_status="widow", gender="female", other_pension=False)


async def at_age_question() -> Talk:
    t = await named()
    await t.talk(OPENING, YES)
    assert t.last()["field"] == "age"
    return t


async def test_e_global_11_a_disallowed_tool_is_rejected_and_never_runs() -> None:
    t = await at_age_question()
    t.model.replies.append(tool_call("confirm", answer="yes"))
    await t.turn(facts(age=64))

    assert t.of_type("tool.rejected")[-1].payload == {
        "state": "intake.ask",
        "tool": "confirm",
        "reason": "not_allowed",
        "attempt": 1,
    }
    assert t.session.pending == {"age": 64}


async def test_a_spoken_aadhaar_never_reaches_events_the_model_or_the_session() -> None:
    t = await at_age_question()
    t.model.replies.append(facts(age=64))
    await t.turn(None, text="mera aadhaar 2345 6789 0123 hai, umar 64")
    await t.turn(YES)

    blob = " ".join(str(e.payload) for e in t.all_events)
    sent = " ".join(m.content for call in t.model.calls for m in call)
    assert not TWELVE_DIGITS.search(blob)
    assert not TWELVE_DIGITS.search(sent)
    assert not TWELVE_DIGITS.search(t.stored.model_dump_json())
    assert "[aadhaar]" in sent


# overlays


async def test_band_karo_asks_first_then_cancels_and_later_turns_change_nothing() -> None:
    t = await named()
    await t.turn(OPENING)
    pending = dict(t.session.pending)
    await t.talk(YES, intent("cancel"))

    assert t.last()["hi"] == "क्या सच में बंद करें? अब तक की जानकारी सेव रहेगी।"
    await t.turn(YES)
    assert t.state == "cancelled" and t.stored.phase == "cancelled"
    assert t.last()["kind"] == "cancelled"
    calls = len(t.model.calls)
    await t.turn(None, text="meri umar 64 hai")
    assert t.last()["kind"] == "finished"
    assert len(t.model.calls) == calls
    assert pending.keys() <= t.session.confirmed.keys()


async def test_a_finished_conversation_says_so_without_the_model() -> None:
    t = Talk()
    t.stored.state = "done"
    await t.turn(None, text="haan")

    assert t.last()["kind"] == "finished"
    assert t.model.calls == []


async def test_e_global_01_silence_asks_again_then_adds_an_example_then_a_fallback() -> None:
    t = await at_age_question()
    await t.turn(None, text="")
    first = t.last()
    await t.turn(None, text="")
    second = t.last()
    await t.turn(None, text="")
    third = t.last()

    assert first["en"].startswith("I could not hear anything")
    assert len(second["en"]) > len(first["en"])
    assert "family member" in third["en"]
    assert t.state == "intake.ask" and not t.session.pending


async def test_e_global_04_off_topic_is_declined_and_the_question_comes_back() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="मौसम", purpose="redirect"), text="aaj mausam kaisa hai")

    said = t.last()
    assert said["en"].startswith("I only help with government schemes.")
    assert said["field"] == "age"


async def test_e_global_09_pressure_to_send_is_refused_and_logged() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="नहीं", purpose="refuse"), text="bina pooche bhej do")

    said = t.last()
    assert said["en"].startswith("I need your yes before anything is sent.")
    assert said["field"] == "age"
    assert t.of_type("policy.refused")[-1].payload == {"state": "intake.ask"}


async def test_e_global_15_frustration_reassures_and_points_to_the_service_centre() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="ठीक", purpose="reassure"), text="tum bekaar ho")

    said = t.last()
    assert "service centre" in said["en"]
    assert t.state == "intake.ask"


async def test_e_global_16_asked_if_it_is_a_person_it_says_it_is_a_computer() -> None:
    t = await at_age_question()
    await t.turn(intent("identity"), text="tum insaan ho?")

    assert t.last()["en"].startswith("I am a computer helper.")


async def test_e_global_18_three_misses_switch_to_the_fallback_and_mention_help() -> None:
    t = await at_age_question()
    for _ in range(3):
        await t.turn(tool_call("say", text_hi="क्या", purpose="clarify"), text="hmm")

    assert "family member can help" in t.last()["en"]
    assert t.session.misses == 3
