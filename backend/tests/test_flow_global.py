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
