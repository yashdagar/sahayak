"""PR #31 review: a fact is committed only when the user's own words were a yes."""

import pytest

from tests.flow import KAMLA_NAME, YES, Talk, correct, facts, intent, named
from tests.scripted import tool_call

AGE = facts(age=64)


async def at_age_readback() -> Talk:
    t = await named()
    await t.turn(AGE)
    assert t.state == "intake.readback"
    return t


def asked_yes_no(t: Talk) -> bool:
    last = t.last()
    return "हाँ या नहीं में बताइए" in last["hi"] and last["expects"] == "yes_no"


@pytest.mark.parametrize("words", ["haan theek hai na", "haan ji bilkul", "koi galti nahi"])
async def test_a_yes_in_the_users_words_commits(words: str) -> None:
    t = await at_age_readback()
    await t.turn(YES, text=words)

    assert t.session.confirmed == {"age": 64}
    assert not t.of_type("confirm.refused")


async def test_nahi_galat_hai_never_commits_even_if_the_model_says_yes() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="nahi galat hai")

    assert t.session.confirmed == {}
    assert t.session.pending == {"age": 64}
    assert asked_yes_no(t)


async def test_live_mahine_ke_teen_hazaar_does_not_commit_the_age() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="mahine ke teen hazaar rupaye")

    assert t.session.confirmed == {}
    assert asked_yes_no(t)
    assert t.of_type("confirm.refused")


async def test_live_mahine_ke_teen_hazaar_as_a_correction_waits_its_own_readback() -> None:
    t = await at_age_readback()
    await t.turn(correct("yes", annual_income=36_000), text="mahine ke teen hazaar rupaye")

    assert t.session.confirmed == {}
    assert t.session.pending == {"age": 64}
    assert t.session.queued == {"annual_income": 36_000}
    assert asked_yes_no(t)
    await t.turn(YES, text="haan")
    assert t.session.confirmed == {"age": 64}
    assert t.session.pending == {"annual_income": 36_000}
    asked = [p.get("field") for p in t.said(t.all_events) if p["state"] == "intake.ask"]
    assert "annual_income" not in asked


async def test_live_nahi_milti_koi_pension_does_not_commit_the_income() -> None:
    t = await named()
    await t.turn(facts(annual_income=36_000))
    await t.turn(correct("yes", other_pension=False), text="nahi milti koi pension")

    assert "annual_income" not in t.session.confirmed
    assert t.session.pending == {"annual_income": 36_000}
    assert t.session.queued == {"other_pension": False}
    assert asked_yes_no(t)


async def test_new_facts_through_record_facts_mid_readback_are_queued_not_merged() -> None:
    t = await at_age_readback()
    await t.turn(facts(other_pension=False), text="pension nahi milti")

    assert t.session.pending == {"age": 64}
    assert t.session.queued == {"other_pension": False}
    await t.turn(YES)
    assert t.session.pending == {"other_pension": False}


async def test_a_genuine_yes_with_a_new_fact_commits_and_reads_the_new_one_back() -> None:
    t = await at_age_readback()
    await t.turn(correct("yes", area_type="rural"), text="haan, aur gaon mein rehti hoon")

    assert t.session.confirmed == {"age": 64}
    assert t.session.pending == {"area_type": "rural"}


async def test_a_bare_haan_answered_with_record_facts_is_a_yes() -> None:
    t = await at_age_readback()
    await t.turn(AGE, text="haan ji")

    assert t.session.confirmed == {"age": 64}
    assert t.of_type("confirm.inferred")


async def test_a_tap_sends_haan_or_nahi_in_devanagari() -> None:
    t = await at_age_readback()
    await t.turn(YES, text="हाँ")
    assert t.session.confirmed == {"age": 64}


async def test_cancelling_needs_a_spoken_yes() -> None:
    t = await named()
    await t.turn(intent("cancel"))
    await t.turn(YES, text="ek minute")

    assert t.state == "cancel.confirm"
    assert asked_yes_no(t)


async def test_coming_for_oneself_needs_a_spoken_yes() -> None:
    t = Talk()
    await t.start()
    await t.turn(YES, text="meri maa")

    assert t.state == "subject.confirm_self"
    assert asked_yes_no(t)


# the spelled name


async def test_live_a_spelled_name_is_joined_before_the_readback() -> None:
    t = Talk()
    await t.start()
    await t.turn(YES)
    await t.turn(facts(full_name_hi="क म ला देवी", full_name_en="K A M L A Devi"))

    assert t.session.pending == {"full_name_hi": "कमला देवी", "full_name_en": "Kamla Devi"}
    assert "कमला देवी" in t.last()["hi"]


async def test_live_haan_that_comes_back_as_the_same_name_confirms_it() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, KAMLA_NAME)
    await t.turn(facts(full_name_hi="कमला  देवी", full_name_en="Kamla Devi"), text="haan")

    assert t.session.subject is not None
    assert t.session.subject.name_hi == "कमला देवी"
    assert t.state == "welcome.greet"


async def test_the_same_name_without_a_yes_is_not_a_confirmation() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, KAMLA_NAME)
    await t.turn(KAMLA_NAME, text="kamla devi")

    assert t.session.subject is None
    assert asked_yes_no(t)


async def test_a_model_yes_on_the_name_readback_needs_the_users_yes() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, KAMLA_NAME)
    await t.turn(YES, text="kamla")

    assert t.session.subject is None
    assert asked_yes_no(t)


# number words


async def test_live_chausath_reaches_the_model_as_64() -> None:
    t = await named()
    await t.turn(AGE, text="meri umar chausath saal hai")

    sent = t.model.calls[-1][-1].content
    assert sent.startswith("meri umar chausath saal hai")
    assert "Number words heard: chausath = 64" in sent
    assert t.memory_history()[-1] == "meri umar chausath saal hai"


async def test_the_system_prompt_keeps_25s_number_word_rule() -> None:
    t = await named()
    await t.turn(AGE)

    assert '"chausath" or "चौंसठ" is 64' in t.model.calls[-1][0].content


async def test_say_carries_an_english_line_in_the_schema() -> None:
    t = await named()
    await t.turn(tool_call("say", text_hi="बताइए?", purpose="greet"))

    assert "text_en" in str(t.model.schemas[-1])
