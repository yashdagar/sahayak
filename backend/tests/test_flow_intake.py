"""#25's dialog behaviour, ported to the tool pipeline, plus the INTAKE and READBACK edge cases."""

from datetime import date

from sahayak.agents.session import Stored
from tests.flow import NO, UNCLEAR, YES, Talk, correct, facts, intent, named
from tests.scripted import tool_call

OPENING = facts(marital_status="widow", gender="female", other_pension=False)
KAMLA = (
    OPENING,
    YES,
    facts(age=64),
    YES,
    facts(area_type="rural"),
    YES,
    facts(annual_income=36_000),
    YES,
)
AGE_64_WOMAN = facts(age=64, gender="female")
DONT_KNOW_INCOME = facts(unknown=("annual_income",))


async def talk(*replies: str) -> Talk:
    t = await named()
    await t.talk(*replies)
    return t


def results(t: Talk) -> dict[str, str]:
    result = t.of_type("eligibility.result")[-1]
    return {r["scheme_id"]: r["status"] for r in result.payload["results"]}


# ported from tests/test_dialog.py


async def test_every_fact_is_read_back_before_it_is_used() -> None:
    t = await talk(AGE_64_WOMAN)

    assert t.state == "intake.readback"
    assert "age" not in t.session.confirmed
    assert t.last()["hi"] == "मैंने समझा: आपकी उम्र 64 साल है और आप महिला हैं। क्या यह सही है?"


async def test_yes_confirms_the_facts_and_moves_to_the_next_question() -> None:
    t = await talk(AGE_64_WOMAN, YES)

    assert t.session.confirmed["age"] == 64
    assert t.last()["kind"] == "question"


async def test_no_drops_the_fact_and_asks_again() -> None:
    t = await talk(facts(age=64), NO)

    assert "age" not in t.session.confirmed
    assert t.session.pending == {}
    assert t.last()["field"] == "age"
    assert t.last()["hi"].startswith("माफ़ कीजिए। सही जानकारी फिर से बताइए।")


async def test_a_correction_in_the_same_breath_replaces_the_wrong_fact() -> None:
    t = await talk(facts(age=64), correct("no", age=62))

    assert t.session.pending["age"] == 62
    assert "62" in t.last()["hi"]


async def test_questions_skip_what_the_user_already_said() -> None:
    t = await talk(OPENING, YES)

    assert t.last()["field"] == "age"


async def test_a_man_is_never_asked_about_a_husband() -> None:
    t = await talk(facts(age=66, gender="male"), YES)

    asked = [p.get("field") for p in t.said(t.all_events)]
    assert "marital_status" not in asked


async def test_kamla_qualifies_for_both_pensions_and_is_asked_to_choose() -> None:
    t = await talk(*KAMLA)

    assert t.state == "scheme.choose"
    assert results(t) == {"up_old_age_pension": "eligible", "up_widow_pension": "eligible"}
    assert "एक ही मिल सकती है" in t.last()["hi"]


async def test_not_knowing_names_the_document_and_moves_on() -> None:
    t = await talk(*KAMLA[:6], DONT_KNOW_INCOME)

    assert t.session.unknown == ["annual_income"]
    assert "तहसील से आय प्रमाण पत्र" in t.last()["hi"]


async def test_an_unknown_fact_shows_up_as_missing_proof_in_the_result() -> None:
    t = await talk(*KAMLA[:6], DONT_KNOW_INCOME)

    assert results(t) == {
        "up_old_age_pension": "missing_proof",
        "up_widow_pension": "missing_proof",
    }


async def test_gibberish_is_met_with_an_apology_and_the_same_question() -> None:
    t = await talk(OPENING, YES, UNCLEAR)

    assert t.last()["kind"] == "clarify"
    assert t.session.asking == "age"
    assert t.state == "intake.ask"


async def test_a_second_miss_adds_an_example_answer() -> None:
    t = await talk(OPENING, YES, UNCLEAR, UNCLEAR)

    assert "जैसे बोलिए" in t.last()["hi"]


async def test_an_unclear_reply_to_a_readback_asks_for_yes_or_no() -> None:
    t = await talk(facts(age=64), UNCLEAR)

    assert t.state == "intake.readback"
    assert "हाँ या नहीं" in t.last()["hi"]


async def test_a_young_married_man_gets_a_clear_no_without_needless_questions() -> None:
    t = await talk(facts(age=30, gender="male", marital_status="married", area_type="urban"), YES)

    asked = [
        p for p in t.said(t.all_events) if p["kind"] == "question" and p["state"] == "intake.ask"
    ]
    assert asked == []
    assert t.last()["kind"] == "result"
    assert "योग्य नहीं" in t.last()["hi"]


async def test_only_questions_that_can_change_the_answer_are_asked() -> None:
    t = await talk(facts(age=30, gender="male", area_type="urban"), YES)

    asked = [p.get("field") for p in t.said(t.all_events) if p["state"] == "intake.ask"]
    assert asked == []
    assert t.state == "elig.result"


async def test_repeating_the_confirmed_name_does_not_read_it_back_again() -> None:
    t = await talk(facts(full_name_hi="कमला देवी", full_name_en="Kamla Devi", age=64))

    assert t.session.pending == {"age": 64}
    assert "नाम" not in t.last()["hi"]


async def test_repeating_a_confirmed_fact_is_not_asked_about_again() -> None:
    t = await talk(facts(age=64), YES, facts(age=64))

    assert t.session.pending == {}
    assert t.last()["kind"] == "clarify"


async def test_a_no_never_also_cancels() -> None:
    t = await talk(facts(age=64), NO)

    assert t.state == "intake.ask"
    assert t.last()["field"] == "age"
    assert not t.of_type("agent.cancelled")


async def test_state_survives_a_json_round_trip() -> None:
    t = await talk(OPENING)
    t.stored = Stored.model_validate(t.stored.model_dump(mode="json"))

    await t.turn(YES)

    assert t.session.confirmed["marital_status"] == "widow"


async def test_unconfirmed_facts_never_reach_the_eligibility_result() -> None:
    t = await talk(OPENING, YES, facts(age=64), YES, facts(area_type="rural"), YES)
    await t.turn(facts(annual_income=36_000))
    await t.turn(NO)
    await t.turn(DONT_KNOW_INCOME)

    assert "annual_income" not in t.session.confirmed
    assert results(t)["up_old_age_pension"] == "missing_proof"


# INTAKE.ASK edge cases


async def test_e_intake_01_extra_facts_share_one_readback() -> None:
    t = await talk(facts(age=64, area_type="rural"))

    assert t.session.pending == {"age": 64, "area_type": "rural"}
    assert t.last()["kind"] == "readback"
    assert "64" in t.last()["hi"] and "गाँव" in t.last()["hi"]


async def test_e_intake_01_every_fact_said_together_is_read_back_and_confirmed_at_once() -> None:
    t = await talk(
        facts(age=64, gender="female", marital_status="widow", area_type="rural"),
    )

    assert list(t.session.pending) == ["age", "gender", "marital_status", "area_type"]
    await t.turn(YES)
    assert t.session.pending == {}
    assert set(t.session.confirmed) >= {"age", "gender", "marital_status", "area_type"}


async def test_e_intake_02_a_range_below_every_limit_is_unknown_not_guessed() -> None:
    t = await talk(facts(unknown=("age",)))

    assert t.session.unknown == ["age"]
    assert "आधार" in t.last()["hi"]


async def test_e_intake_02_the_card_lists_the_age_limits_from_the_rules() -> None:
    t = await talk(OPENING, YES)
    await t.turn(facts(age=60))

    card = t.model.calls[-1][0].content
    assert "every age limit ([18, 60])" in card


async def test_e_intake_03_a_birth_year_becomes_an_approximate_age() -> None:
    t = await talk(facts(date_of_birth="1962"))

    assert t.session.pending == {"age": date.today().year - 1962}
    assert t.session.approx == ["age"]
    assert "लगभग" in t.last()["hi"]


async def test_e_intake_04_someone_elses_age_is_not_recorded() -> None:
    t = await talk(OPENING, YES, facts(about="member:beta", age=30))

    assert t.session.pending == {}
    assert "age" not in t.session.confirmed
    assert "अपनी जानकारी" in t.last()["hi"]
    assert t.last()["hi"].endswith("आपकी उम्र कितनी है?")


async def test_e_intake_05_a_monthly_income_is_read_back_monthly_and_yearly() -> None:
    t = await talk(facts(annual_income=93_600))

    said = t.last()["hi"]
    assert "7,800" in said and "93,600" in said


async def test_e_intake_06_no_income_is_zero() -> None:
    t = await talk(facts(annual_income=0))

    assert t.session.pending == {"annual_income": 0}
    assert "कोई कमाई नहीं" in t.last()["hi"]


async def test_e_intake_07_pata_nahi_names_the_document_and_asks_the_next_field() -> None:
    t = await talk(
        OPENING, YES, facts(age=64), YES, facts(area_type="rural"), YES, DONT_KNOW_INCOME
    )

    assert t.session.unknown == ["annual_income"]
    assert t.of_type("eligibility.result")


async def test_e_intake_09_husband_left_is_separated_not_widow() -> None:
    t = await talk(facts(marital_status="separated", gender="female"), YES)

    assert t.session.confirmed["marital_status"] == "separated"
    asked = [p.get("field") for p in t.said(t.all_events) if p["state"] == "intake.ask"]
    assert "marital_status" not in asked


async def test_e_intake_10_the_current_state_wins_and_is_read_back() -> None:
    t = await talk(facts(other_pension=False))

    assert t.session.pending == {"other_pension": False}
    assert "कोई सरकारी पेंशन नहीं" in t.last()["hi"]


async def test_e_intake_11_impossible_values_are_dropped_and_count_as_a_miss() -> None:
    t = await talk(OPENING, YES)
    for value in (150, 5):
        await t.turn(facts(age=value))
        assert t.session.pending == {}
        assert t.last()["kind"] == "clarify"
    await t.turn(facts(annual_income=-5))

    assert t.session.misses == 3
    assert t.session.pending == {}


async def test_e_intake_12_age_59_is_recorded_as_59() -> None:
    t = await talk(facts(age=59), YES)

    assert t.session.confirmed["age"] == 59


async def test_record_facts_with_a_key_outside_the_catalog_is_rejected_and_retried() -> None:
    t = await named()
    t.model.replies.append(facts(shoe_size=9))
    await t.turn(facts(age=64))

    rejected = t.of_type("tool.rejected")
    assert rejected[-1].payload["reason"] == "not_in_catalog"
    assert t.session.pending == {"age": 64}
    assert "shoe_size" in t.model.calls[-1][-1].content


async def test_an_aadhaar_number_key_is_never_recorded() -> None:
    t = await named()
    t.model.replies.append(facts(aadhaar_number="x"))
    await t.turn(facts(age=64))

    assert t.of_type("tool.rejected")[-1].payload["reason"] == "not_in_catalog"
    assert "aadhaar_number" not in t.session.pending


# INTAKE.READBACK edge cases


async def test_e_readback_01_haan_commits_everything_pending() -> None:
    t = await talk(AGE_64_WOMAN, YES)

    assert t.session.confirmed == {"age": 64, "gender": "female"}
    assert t.state == "intake.ask"


async def test_e_readback_02_nahi_with_one_fact_drops_it_and_reasks_that_field() -> None:
    t = await talk(facts(area_type="rural"), NO)

    assert t.session.pending == {}
    assert t.last()["field"] == "area_type"


async def test_e_readback_03_nahi_with_several_facts_asks_which_is_wrong() -> None:
    t = await talk(AGE_64_WOMAN, NO)

    assert t.last()["hi"] == "कौन सी बात गलत है?"
    assert t.last()["expects"] == "open"
    await t.turn(facts(age=62))
    assert t.session.pending == {"age": 62, "gender": "female"}
    await t.turn(YES)
    assert t.session.confirmed == {"age": 62, "gender": "female"}


async def test_e_readback_04_a_correction_is_read_back_again() -> None:
    t = await talk(facts(age=64), correct("no", age=62))

    assert t.state == "intake.readback"
    assert "62" in t.last()["hi"] and "64" not in t.last()["hi"]


async def test_e_readback_05_yes_with_a_correction_commits_the_rest() -> None:
    t = await talk(AGE_64_WOMAN, correct("yes", age=62))

    assert t.session.confirmed == {"gender": "female"}
    assert t.session.pending == {"age": 62}
    assert t.last()["kind"] == "readback"


async def test_e_readback_06_yes_with_a_new_fact_reads_the_new_one_back() -> None:
    t = await talk(facts(age=64), correct("yes", area_type="rural"))

    assert t.session.confirmed == {"age": 64}
    assert t.session.pending == {"area_type": "rural"}


async def test_a_correction_repeating_a_known_value_is_not_read_back_again() -> None:
    t = await talk(facts(age=64), YES, facts(area_type="rural"), correct("yes", age=64))

    assert t.session.confirmed == {"age": 64, "area_type": "rural"}
    assert t.session.pending == {}
    assert t.state == "intake.ask"


async def test_e_readback_07_unclear_counts_as_a_miss() -> None:
    t = await talk(facts(age=64), UNCLEAR)

    assert t.session.misses == 1
    assert t.last()["hi"] == "हाँ या नहीं में बताइए: क्या यह सही है?"


async def test_e_readback_07_the_models_own_words_are_never_used_in_a_readback() -> None:
    t = await talk(facts(age=64), UNCLEAR)

    assert "फिर से बताइए?" not in t.last()["hi"]


async def test_a_readback_cannot_pause_or_cancel() -> None:
    t = await talk(facts(age=64))
    t.model.replies.append(intent("pause"))
    await t.turn(intent("cancel"))

    assert t.state == "intake.readback"
    assert t.last()["kind"] == "clarify"
    assert t.of_type("tool.rejected")[-1].payload["reason"] == "not_allowed"


async def test_every_spoken_line_says_what_it_expects() -> None:
    t = await talk(*KAMLA)

    assert all(
        p.get("expects") in {"open", "yes_no", "number", "choice", "document", "tap"}
        for p in t.said(t.all_events)
    )
    expects = {p["field"]: p["expects"] for p in t.said(t.all_events) if p["state"] == "intake.ask"}
    assert expects == {"age": "number", "area_type": "choice", "annual_income": "number"}


async def test_a_fresh_talk_has_no_facts() -> None:
    t = Talk()
    await t.start()

    assert t.session.confirmed == {}


async def test_a_bare_haan_to_a_readback_answered_with_say_still_commits() -> None:
    t = await talk(OPENING)
    await t.turn(tool_call("say", text_hi="क्या यह सही है?", purpose="clarify"), text="haan")

    assert t.of_type("confirm.inferred")
    assert t.session.confirmed["marital_status"] == "widow"


async def test_age_and_gender_are_asked_together_and_both_answers_are_read_back_at_once() -> None:
    t = await named()
    await t.talk(intent("apply"))
    assert t.last()["en"].endswith("How old are you, and are you a woman or a man?")

    await t.talk(facts(age=21, gender="male"))

    assert t.state == "intake.readback"
    assert t.session.pending == {"age": 21, "gender": "male"}
