"""ELIG.RESULT, SCHEME.CHOOSE, SCHEME.CONFIRM and PLAN.PREREQUISITES edge cases."""

import json
import re

import pytest

from sahayak.agents import schemes
from sahayak.agents.session import Stored
from sahayak.eligibility.schemes import OLD_AGE_PENSION
from tests.flow import NO, YES, Talk, facts, intent, named
from tests.scripted import tool_call

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")
OLD_AGE, WIDOW = "up_old_age_pension", "up_widow_pension"
CERTIFICATE, RATION = "up_income_certificate", "up_ration_card"

WIDOW_64 = facts(marital_status="widow", gender="female", other_pension=False)
KAMLA = (
    WIDOW_64,
    YES,
    facts(age=64),
    YES,
    facts(area_type="rural"),
    YES,
    facts(annual_income=30_000),
    YES,
)
AAP_BATAO = tool_call("choose_scheme", ordinal=0)


def choose(**args: object) -> str:
    return tool_call("choose_scheme", **args)


def why(question: str = "kyun?") -> str:
    return tool_call("answer_about_scheme", scheme_id=OLD_AGE, question=question)


async def talk(*replies: str, focus: list[str] | None = None) -> Talk:
    t = await named()
    if focus is not None:
        await t.turn(intent("apply", scheme_focus=focus))
    await t.talk(*replies)
    return t


async def at_choice() -> Talk:
    return await talk(*KAMLA)


def spoken(t: Talk) -> str:
    return " ".join(p["hi"] for p in t.said(t.all_events))


def statuses(t: Talk) -> dict[str, str]:
    result = t.of_type("eligibility.result")[-1]
    return {r["scheme_id"]: r["status"] for r in result.payload["results"]}


# ELIG.RESULT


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


async def test_after_the_reasons_anything_else_ends_kindly() -> None:
    t = await talk(
        facts(age=30, gender="male", marital_status="married", area_type="urban"), YES, YES
    )
    await t.turn(tool_call("say", text_hi="ठीक है", purpose="clarify"))

    assert t.state == "done"
    assert t.last()["expects"] == "open"


async def test_missing_proof_the_certificate_can_settle_offers_the_pensions() -> None:
    t = await talk(*KAMLA[:6], facts(unknown=("annual_income",)))

    assert t.state == "scheme.choose"
    said = t.last()["hi"]
    assert "तहसील से आय प्रमाण पत्र" in said
    assert "वृद्धावस्था पेंशन और विधवा पेंशन के लिए आय प्रमाण पत्र से पक्का पता चलेगा" in said


async def test_missing_proof_nothing_here_can_make_names_the_document_and_stops() -> None:
    t = await talk(
        WIDOW_64, YES, facts(unknown=("age",)), facts(area_type="rural"), YES,
        facts(annual_income=30_000), YES,
    )  # fmt: skip

    assert t.state == "done"
    assert "आधार कार्ड" in t.last()["hi"]
    assert not t.session.scheme_options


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


# SCHEME.CHOOSE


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


async def test_e_scheme_05_a_pension_and_the_ration_card_are_queued_in_order() -> None:
    t = await talk(*KAMLA, focus=[OLD_AGE, RATION])
    await t.turn(choose(scheme_id="both"), text="dono")

    assert t.session.scheme_candidate == OLD_AGE
    assert [(x.scheme_id, x.status) for x in t.session.tasks] == [(RATION, "queued")]
    assert "राशन कार्ड का फ़ॉर्म इसके बाद भरेंगे" in t.last()["hi"]
    await t.turn(YES)
    assert [(x.scheme_id, x.status) for x in t.session.tasks] == [
        (OLD_AGE, "active"),
        (RATION, "queued"),
    ]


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


# SCHEME.CONFIRM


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


# PLAN.PREREQUISITES


async def at_plan() -> Talk:
    t = await at_choice()
    await t.talk(AAP_BATAO, YES)
    return t


async def test_the_plan_asks_whether_the_certificate_is_already_there() -> None:
    t = await at_plan()

    last = t.last()
    assert last["expects"] == "yes_no"
    assert "तहसील का आय प्रमाण पत्र चाहिए। क्या आपके पास यह पहले से है?" in last["hi"]


async def test_with_a_certificate_the_pension_application_opens() -> None:
    t = await at_plan()
    await t.turn(YES)

    assert t.applications.started == [OLD_AGE]
    assert t.of_type("form.opened")[0].payload["scheme_id"] == OLD_AGE
    assert t.state == "done"
    assert "फ़ॉर्म खुल गया है" in t.last()["hi"]


async def test_e_plan_01_without_one_the_certificate_comes_first_and_the_pension_waits() -> None:
    t = await at_plan()
    await t.turn(NO)
    assert "पहले आय प्रमाण पत्र बनवा देते हैं, फिर वृद्धावस्था पेंशन का फ़ॉर्म" in t.last()["hi"]
    await t.turn(YES)

    tasks = [(x.scheme_id, x.status, x.waiting_for) for x in t.session.tasks]
    assert tasks == [(CERTIFICATE, "active", None), (OLD_AGE, "waiting", CERTIFICATE)]
    assert t.of_type("plan.updated")[-1].payload["tasks"][1]["status"] == "waiting"
    assert t.applications.started == [CERTIFICATE]
    said = t.last()["hi"]
    assert "आय प्रमाण पत्र का फ़ॉर्म खुल गया है" in said
    assert "मिलते ही वृद्धावस्था पेंशन का फ़ॉर्म पूरा करेंगे" in said


async def test_e_plan_02_no_to_the_plan_parks_the_pension_and_names_the_tehsil() -> None:
    t = await at_plan()
    await t.talk(NO, NO)

    assert t.state == "paused"
    assert [(x.scheme_id, x.status) for x in t.session.tasks] == [(OLD_AGE, "parked")]
    assert "तहसील से बनवा लीजिए" in t.last()["hi"]
    assert t.applications.started == []

    await t.turn(intent("resume"), text="aage")
    assert t.state == "plan.prerequisites"
    assert "क्या आपके पास यह पहले से है?" in t.last()["hi"]
    await t.turn(YES)
    assert t.applications.started == [OLD_AGE]


async def test_an_answer_while_parked_resumes_the_plan_directly() -> None:
    t = await at_plan()
    await t.talk(NO, NO)
    await t.turn(YES, text="haan, ban gaya")

    assert t.applications.started == [OLD_AGE]


async def test_the_commit_guard_holds_at_the_plan() -> None:
    t = await at_plan()
    await t.turn(YES, text="mujhe nahi pata")

    assert t.state == "plan.prerequisites"
    assert t.applications.started == []
    assert t.last()["expects"] == "yes_no"


async def test_an_application_already_open_is_said_not_raised() -> None:
    t = await at_plan()
    t.applications.started.append(WIDOW)
    await t.turn(YES)

    assert t.state == "done"
    assert "एक आवेदन पहले से खुला है" in t.last()["hi"]


async def test_the_ration_card_asked_for_alone_says_its_form_comes_later() -> None:
    t = await talk(focus=[RATION])
    await t.turn(YES)

    assert t.state == "done"
    assert "फ़ॉर्म भरते समय" in t.last()["hi"]
    assert t.applications.started == []


# data, not code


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


async def test_tasks_survive_a_json_round_trip() -> None:
    t = await at_plan()
    await t.talk(NO, YES)

    restored = Stored.model_validate(json.loads(t.stored.model_dump_json()))
    assert restored.session.tasks == t.session.tasks


# the Kamla persona, end to end


async def test_kamla_without_a_certificate_reaches_the_plan_and_the_certificate_form() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, tool_call("record_facts", about="subject", facts={
        "full_name_hi": "कमला देवी", "full_name_en": "Kamla Devi"}), YES)  # fmt: skip
    await t.turn(WIDOW_64, text="pati guzar gaye, koi pension nahi milti")
    await t.turn(YES)
    await t.turn(facts(age=64), text="mera aadhaar 2345 6789 0123 hai, umar 64")
    await t.talk(YES, facts(area_type="rural"), YES)
    await t.talk(facts(annual_income=30_000), YES)
    assert t.state == "scheme.choose"
    await t.turn(AAP_BATAO, text="aap hi batao")
    await t.talk(YES, NO, YES)

    assert t.state == "done"
    assert t.session.chosen_scheme == OLD_AGE
    assert [x.status for x in t.session.tasks] == ["active", "waiting"]
    assert t.applications.started == [CERTIFICATE]
    assert all("expects" in p for p in t.said(t.all_events))
    trail = [p["state"] for p in t.said(t.all_events)]
    for state in ("scheme.choose", "scheme.confirm", "plan.prerequisites", "form.start"):
        assert state in trail
    events = json.dumps([e.payload for e in t.all_events], ensure_ascii=False)
    sent = json.dumps([[m.content for m in call] for call in t.model.calls], ensure_ascii=False)
    assert not TWELVE_DIGITS.search(events)
    assert not TWELVE_DIGITS.search(sent)
    assert not TWELVE_DIGITS.search(t.stored.model_dump_json())
    assert "[aadhaar]" in sent


async def test_a_bare_haan_answered_with_say_still_confirms() -> None:
    t = await at_choice()
    await t.turn(choose(ordinal=1))
    await t.turn(tool_call("say", text_hi="क्या आप पक्का हैं?", purpose="clarify"), text="haan")

    assert t.of_type("confirm.inferred")
    assert t.session.chosen_scheme == OLD_AGE
