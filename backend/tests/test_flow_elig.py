import json

import pytest

from sahayak.agents import schemes
from sahayak.eligibility.schemes import OLD_AGE_PENSION
from tests.flow import NO, UNCLEAR, YES, facts
from tests.scheme_talk import (
    AAP_BATAO,
    CERTIFICATE,
    INCOME_UNKNOWN,
    KAMLA,
    OLD_AGE,
    RATION,
    WIDOW,
    WIDOW_64,
    at_choice,
    spoken,
    statuses,
    talk,
    why,
)
from tests.scripted import tool_call


async def test_the_result_event_keeps_the_shape_the_app_and_forms_routes_read() -> None:
    t = await at_choice()

    payload = t.of_type("eligibility.result")[-1].payload
    assert set(payload) == {"results", "closest_scheme_id"}
    assert set(payload["results"][0]) == {
        "scheme_id",
        "name_en",
        "name_hi",
        "status",
        "failed",
        "missing",
        "source_url",
        "benefit_en",
        "benefit_hi",
        "choose_one_of",
    }
    assert payload["results"][0]["choose_one_of"] == [WIDOW]


async def test_only_confirmed_facts_reach_the_rules() -> None:
    t = await talk(*KAMLA[:6], facts(annual_income=30_000), NO, facts(unknown=("annual_income",)))

    assert statuses(t) == {OLD_AGE: "missing_proof", WIDOW: "missing_proof"}


async def test_e_elig_01_one_scheme_names_it_with_its_benefit_and_asks_once() -> None:
    t = await talk(
        facts(age=64), YES, facts(area_type="rural"), YES, facts(annual_income=30_000), YES,
        facts(other_pension=False), YES,
        focus=[OLD_AGE],
    )  # fmt: skip

    assert t.state == "scheme.confirm"
    last = t.last()
    assert last["expects"] == "yes_no"
    assert "वृद्धावस्था पेंशन" in last["hi"] and "1,000" in last["hi"]
    assert last["hi"].endswith("?") and last["hi"].count("?") == 1


async def test_e_elig_02_both_pensions_are_numbered_with_only_one_payable() -> None:
    t = await at_choice()

    last = t.last()
    assert t.state == "scheme.choose"
    assert last["expects"] == "choice"
    assert "एक ही मिल सकती है" in last["hi"]
    assert "1. वृद्धावस्था पेंशन" in last["hi"] and "2. विधवा पेंशन" in last["hi"]
    assert t.session.scheme_options == [OLD_AGE, WIDOW]


async def test_e_elig_03_a_pension_and_the_ration_card_asked_for_are_both_offered() -> None:
    t = await talk(*KAMLA, focus=[OLD_AGE, RATION])

    assert t.state == "scheme.choose"
    assert t.session.scheme_options == [OLD_AGE, RATION]
    assert "एक ही" not in t.last()["hi"]


async def test_the_ration_card_is_never_offered_unless_the_user_asked_for_it() -> None:
    t = await at_choice()
    await t.turn(AAP_BATAO)
    await t.turn(YES)
    await t.turn(YES)

    assert RATION not in t.session.scheme_options
    assert all(RATION not in json.dumps(e.payload) for e in t.all_events if "scheme" in e.type)
    assert "फ़ॉर्म भरते समय" not in spoken(t)
    assert t.of_type("form.opened")


async def test_a_pension_focus_never_lists_the_ration_card() -> None:
    t = await talk(*KAMLA, focus=[OLD_AGE, WIDOW])

    assert t.session.scheme_options == [OLD_AGE, WIDOW]
    assert "राशन" not in t.last()["hi"]


async def test_e_elig_04_age_59_says_when_the_pension_opens() -> None:
    t = await talk(facts(gender="female", marital_status="married", age=59), YES)

    assert t.state == "elig.result"
    said = t.last()["hi"]
    assert "अभी उम्र 59 साल है; 60 साल होने पर वृद्धावस्था पेंशन" in said
    assert t.last()["expects"] == "open"


async def test_e_elig_05_a_spoken_income_over_the_limit_says_the_certificate_decides() -> None:
    t = await talk(
        facts(age=64), YES, facts(area_type="rural"), YES, facts(annual_income=50_000), YES,
        focus=[OLD_AGE],
    )  # fmt: skip

    assert statuses(t) == {OLD_AGE: "not_eligible"}
    said = t.last()["hi"]
    assert "46,080" in said
    assert "आय प्रमाण पत्र से फ़ैसला होगा" in said


async def test_e_elig_06_disagreeing_repeats_the_rule_its_source_and_the_seva_kendra() -> None:
    t = await talk(
        facts(age=64), YES, facts(area_type="rural"), YES, facts(annual_income=50_000), YES,
        focus=[OLD_AGE],
    )  # fmt: skip
    await t.turn(why("galat hai, mujhe milni chahiye"), text="galat hai, mujhe milni chahiye")

    said = t.last()["hi"]
    assert "myscheme.gov.in" in said and "सेवा केंद्र" in said
    assert t.state == "elig.result"
    assert statuses(t) == {OLD_AGE: "not_eligible"}


async def test_e_elig_07_kyun_gives_every_failed_reason_one_sentence_each() -> None:
    t = await talk(
        facts(age=30, gender="male", marital_status="married", area_type="urban"), YES, YES
    )
    await t.turn(why())

    result = t.of_type("eligibility.result")[-1].payload["results"]
    reasons = [r["hi"] for scheme in result for r in scheme["failed"]]
    said = t.last()["hi"]
    assert len(reasons) >= 3
    assert all(reason in said for reason in reasons)


async def test_e_elig_08_a_widow_over_60_is_not_capped_by_default() -> None:
    t = await talk(*KAMLA[:2], facts(age=75), YES, *KAMLA[4:])

    assert statuses(t)[WIDOW] == "eligible"


async def test_e_elig_11_the_income_certificate_goes_straight_to_its_confirmation() -> None:
    t = await talk(focus=[CERTIFICATE])

    assert t.state == "scheme.confirm"
    assert not t.of_type("eligibility.result")
    await t.turn(YES)
    assert t.applications.started == [CERTIFICATE]
    assert t.state == "done"


async def test_names_and_benefits_come_from_the_scheme_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    changed = dict(schemes.entries())
    changed[OLD_AGE] = changed[OLD_AGE].model_copy(update={"benefit_hi": "बदला हुआ लाभ"})
    monkeypatch.setattr(schemes, "entries", lambda: changed)

    t = await at_choice()

    assert "1. वृद्धावस्था पेंशन: बदला हुआ लाभ" in t.last()["hi"]


async def test_the_age_limit_spoken_comes_from_the_rule() -> None:
    limit = next(c.value for c in OLD_AGE_PENSION.conditions if c.field == "age")
    t = await talk(facts(gender="female", marital_status="married", age=59), YES)

    assert f"{limit} साल होने पर" in t.last()["hi"]


async def test_nothing_fitting_goes_back_to_the_welcome_after_the_reasons() -> None:
    t = await talk(
        facts(age=30, gender="male", marital_status="married", area_type="urban"), YES, YES
    )
    await t.turn(tool_call("say", text_hi="ठीक है", purpose="clarify"), text="theek hai")

    assert t.state == "welcome.greet"
    last = t.last()
    assert "किसी और के लिए जानकारी भरनी हो" in last["hi"]
    assert last["hi"].endswith("और किस काम में मदद चाहिए?")
    assert last["expects"] == "open"


async def test_an_unclear_reply_at_the_welcome_repeats_the_welcome_question() -> None:
    t = await talk(
        facts(age=30, gender="male", marital_status="married", area_type="urban"), YES, YES
    )
    await t.turn(tool_call("say", text_hi="ठीक है", purpose="clarify"), text="theek hai")
    await t.turn(UNCLEAR, text="hmm")

    said = t.last()["hi"]
    assert "और किस काम में मदद चाहिए?" in said
    assert "मैंने समझा" not in said


async def test_kyun_still_explains_before_going_back_to_the_welcome() -> None:
    t = await talk(
        facts(age=30, gender="male", marital_status="married", area_type="urban"), YES, YES
    )
    await t.turn(why())

    assert t.state == "elig.result"
    assert "सेवा केंद्र" in t.last()["hi"]


async def test_the_certificate_is_named_once_when_the_income_was_just_unknown() -> None:
    t = await talk(*KAMLA[:6], INCOME_UNKNOWN)

    assert t.state == "scheme.choose"
    said = t.last()["hi"]
    assert said.count("आय प्रमाण पत्र") == 1
    assert "से पक्का पता चलेगा" not in said


async def test_the_certificate_is_named_at_the_result_when_the_income_was_unknown_earlier() -> None:
    t = await talk(WIDOW_64, YES, INCOME_UNKNOWN, facts(age=64), YES, facts(area_type="rural"), YES)

    assert t.state == "scheme.choose"
    assert "वृद्धावस्था पेंशन और विधवा पेंशन के लिए आय प्रमाण पत्र से पक्का पता चलेगा" in (t.last()["hi"])


async def test_missing_proof_nothing_here_can_make_names_the_document_and_goes_back() -> None:
    t = await talk(
        WIDOW_64, YES, facts(unknown=("age",)), facts(area_type="rural"), YES,
        facts(annual_income=30_000), YES,
    )  # fmt: skip

    assert t.state == "welcome.greet"
    assert "आधार कार्ड" in t.last()["hi"]
    assert not t.session.scheme_options
