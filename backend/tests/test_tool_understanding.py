"""tests/test_model_understanding.py ported: the same guarantees, now through tool calls."""

import pytest

from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from sahayak.core.config import Settings
from sahayak.dialog.understanding import UnderstandingUnavailable
from sahayak.main import default_model
from tests.flow import YES, Talk, correct, facts, intent, named
from tests.scripted import ScriptedModel, tool_call


async def test_facts_from_the_model_become_pending_facts() -> None:
    t = await named()
    await t.turn(facts(age=64, marital_status="widow"))

    assert t.session.pending == {"age": 64, "marital_status": "widow"}


async def test_a_name_comes_back_in_both_scripts() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, facts(full_name_hi="कमला देवी", full_name_en="Kamla Devi"))

    assert t.session.pending == {"full_name_hi": "कमला देवी", "full_name_en": "Kamla Devi"}


async def test_a_name_with_digits_is_dropped() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, facts(full_name_hi="कमला 2", full_name_en="Kamla 2"))

    assert t.session.pending == {}


async def test_values_outside_the_catalog_rules_are_dropped() -> None:
    t = await named()
    await t.turn(facts(age=400, area_type="moon", gender="female"))

    assert t.session.pending == {"gender": "female"}


async def test_reply_command_and_unknown_are_read() -> None:
    t = await named()
    await t.turn(facts(age=64))
    await t.turn(correct("no"))
    assert t.session.pending == {}
    await t.turn(intent("pause"))
    assert t.state == "paused"
    await t.turn(facts(unknown=("age", "shoe_size")))
    assert t.session.unknown == ["age"]


async def test_text_that_is_not_json_is_retried_then_clarified() -> None:
    t = await named()
    t.model.replies.append("sorry, I cannot help")
    await t.turn("still not json")

    assert [e.payload["reason"] for e in t.of_type("tool.rejected")] == ["invalid_json"] * 2
    assert t.last()["kind"] == "clarify"


async def test_an_aadhaar_number_never_reaches_the_model() -> None:
    t = await named()
    await t.turn(facts(age=64), text="mera aadhaar 2345 6789 0123 hai")

    sent = " ".join(m.content for m in t.model.calls[-1])
    assert "2345" not in sent
    assert "[aadhaar]" in sent


async def test_the_model_is_told_which_question_is_being_answered() -> None:
    t = await named()
    await t.talk(facts(gender="female"), YES)
    await t.turn(facts(age=64))

    system = t.model.calls[-1][0].content
    assert 'You asked: "आपकी उम्र कितनी है?"' in system
    assert "- age: number" in system
    assert t.model.schemas[-1] is not None


async def test_a_model_outage_becomes_understanding_unavailable_with_a_retry_time() -> None:
    t = await named()
    t.model = ProviderChain([ScriptedModel(RateLimited("groq", 9), name="groq")])  # type: ignore[assignment]

    with pytest.raises(UnderstandingUnavailable) as unavailable:
        await t.turn(None)

    assert unavailable.value.retry_after == 9


async def test_a_model_outage_leaves_the_session_untouched() -> None:
    t = await named()
    before = t.stored.model_dump()
    t.model = ProviderChain([ScriptedModel(RateLimited("groq", 9), name="groq")])  # type: ignore[assignment]

    with pytest.raises(UnderstandingUnavailable):
        await t.turn(None)

    assert t.stored.model_dump() == before


def test_a_groq_or_gemini_key_turns_the_pipeline_model_on() -> None:
    assert default_model(Settings(_env_file=None, gemini_api_key="m")) is not None


def test_without_a_model_key_there_is_no_model() -> None:
    assert default_model(Settings(_env_file=None)) is None


async def test_say_never_carries_a_tool_the_state_does_not_allow() -> None:
    t = await named()
    t.model.replies.append(tool_call("choose_scheme", ordinal=1))
    await t.turn(tool_call("say", text_hi="बताइए?", purpose="clarify"))

    assert t.of_type("tool.rejected")[-1].payload["tool"] == "choose_scheme"
