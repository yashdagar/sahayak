import logging

import pytest

from tests.flow import NO, YES, facts, intent
from tests.scheme_talk import (
    AAP_BATAO,
    CERTIFICATE,
    KAMLA,
    OLD_AGE,
    RATION,
    WIDOW,
    at_choice,
    choose,
    talk,
    why,
)
from tests.scripted import tool_call


async def test_e_scheme_01_an_ordinal_picks_that_option() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=2))

    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == WIDOW
    assert "विधवा पेंशन" in t.last()["hi"]


async def test_e_scheme_02_the_card_maps_nicknames_from_the_scheme_data() -> None:
    t = await at_choice()
    await t.turn(choose(scheme_id=OLD_AGE), text="budhape wali")

    card = t.model.calls[-1][0].content
    assert "budhapa pension" in card and "vidhwa pension" in card
    assert t.session.scheme_candidate == OLD_AGE


async def test_e_scheme_03_aap_hi_batao_recommends_with_its_reason() -> None:
    t = await at_choice()
    await t.turn(AAP_BATAO, text="aap hi batao")

    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == OLD_AGE
    said = t.last()["hi"]
    assert said.startswith("मेरी सलाह: वृद्धावस्था पेंशन, क्योंकि इसमें पति का मृत्यु प्रमाण पत्र")


async def test_e_scheme_04_both_pensions_cannot_be_taken() -> None:
    t = await at_choice()
    await t.turn(choose(scheme_id="both"), text="dono")

    assert t.state == "scheme.choose"
    said = t.last()["hi"]
    assert "एक ही मिल सकती है" in said and "मेरी सलाह: वृद्धावस्था पेंशन" in said
    assert said.endswith("नंबर बोलिए।")
    assert not t.session.tasks


async def test_e_scheme_06_a_question_about_the_difference_comes_back_to_the_choice() -> None:
    t = await at_choice()
    await t.turn(why("dono mein fark kya hai?"), text="dono mein fark kya hai?")

    assert t.state == "scheme.choose"
    assert "नंबर बोलिए" in t.last()["hi"]


async def test_e_scheme_07_an_ineligible_pick_says_why_and_offers_the_options_again() -> None:
    t = await talk(*KAMLA[:6], facts(annual_income=100_000), YES, focus=[OLD_AGE, WIDOW, RATION])
    assert t.session.scheme_options == [WIDOW, RATION]

    await t.turn(choose(scheme_id=OLD_AGE), text="budhapa pension")

    assert t.state == "scheme.choose"
    said = t.last()["hi"]
    assert "46,080" in said and "1. विधवा पेंशन" in said
    assert t.session.scheme_candidate is None


async def test_an_ordinal_beyond_the_options_is_rejected_and_retried() -> None:
    t = await at_choice()
    t.model.replies += [choose(ordinal=5), choose(ordinal=1)]
    await t.turn(None, text="paanchwa")

    assert t.of_type("tool.rejected")
    assert t.session.scheme_candidate == OLD_AGE


async def test_three_misses_at_the_choice_fall_back_to_numbered_options() -> None:
    t = await at_choice()
    unclear = tool_call("say", text_hi="फिर से बताइए", purpose="clarify")
    await t.talk(unclear, unclear, unclear)

    assert t.last()["expects"] == "choice"
    assert "नीचे दबाइए" in t.last()["hi"]


async def test_confirming_records_the_scheme_and_goes_to_the_plan() -> None:
    t = await at_choice()
    await t.talk(choose(ordinal=1), YES)

    assert t.session.chosen_scheme == OLD_AGE
    assert [e.payload for e in t.of_type("scheme.chosen")] == [{"scheme_id": OLD_AGE}]
    assert t.state == "plan.prerequisites"


async def test_no_at_the_confirmation_offers_the_other_scheme() -> None:
    t = await at_choice()
    await t.talk(choose(ordinal=1), NO)

    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == WIDOW
    assert t.session.scheme_options == [WIDOW]


async def test_no_to_the_only_scheme_ends_without_a_form() -> None:
    t = await talk(focus=[CERTIFICATE])
    await t.turn(NO)

    assert t.state == "done"
    assert t.applications.started == []


async def test_the_commit_guard_holds_at_the_confirmation() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(YES, text="mahine ke teen hazaar")

    assert t.state == "scheme.confirm"
    assert t.session.chosen_scheme is None
    assert t.of_type("confirm.refused")
    assert t.last()["expects"] == "yes_no"


async def test_e_scheme_08_abhi_nahi_pauses_and_comes_back_to_the_question() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(intent("pause"), text="abhi nahi, baad mein")

    assert t.state == "paused"
    assert t.session.return_to == "scheme.confirm"
    await t.turn(intent("resume"), text="aage")
    assert t.state == "scheme.confirm"
    assert "इसका फ़ॉर्म भरें?" in t.last()["hi"]


async def test_e_scheme_09_a_yes_with_a_question_still_commits() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(YES, text="haan, kitne din mein milega?")

    assert t.session.chosen_scheme == OLD_AGE
    assert t.state == "plan.prerequisites"


async def test_a_bare_haan_answered_with_say_still_confirms() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(tool_call("say", text_hi="क्या आप पक्का हैं?", purpose="clarify"), text="haan")

    assert t.of_type("confirm.inferred")
    assert t.session.chosen_scheme == OLD_AGE


async def test_e_scheme_05_a_pension_and_the_ration_card_are_one_form_at_a_time() -> None:
    t = await talk(*KAMLA, focus=[OLD_AGE, RATION])
    await t.turn(choose(scheme_id="both"), text="dono")

    assert t.session.scheme_candidate == OLD_AGE
    assert "एक बार में एक फ़ॉर्म भरते हैं" in t.last()["hi"]
    await t.turn(YES)
    assert [(x.scheme_id, x.status) for x in t.session.tasks] == [(OLD_AGE, "active")]


async def test_an_inferred_yes_is_logged_with_the_models_tool(
    caplog: pytest.LogCaptureFixture,
) -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    with caplog.at_level(logging.INFO, logger="sahayak.agents"):
        await t.turn(tool_call("say", text_hi="क्या पक्का?", purpose="clarify"), text="haan")

    payload = t.of_type("confirm.inferred")[-1].payload
    assert payload["tool"] == "say" and payload["purpose"] == "clarify"
    logged = [r for r in caplog.records if r.getMessage() == "confirm.inferred"]
    assert logged and logged[0].fields["tool"] == "say"  # type: ignore[attr-defined]


async def test_a_bare_yes_never_overrides_a_choice() -> None:
    t = await at_choice()
    await t.turn(tool_call("say", text_hi="फिर से बताइए", purpose="clarify"), text="haan")

    assert not t.of_type("confirm.inferred")
    assert t.state == "scheme.choose"
