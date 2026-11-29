"""WELCOME.GREET edge cases."""

from sahayak.agents.session import Person
from sahayak.people.directory import OpenWork
from tests.flow import NO, UNCLEAR, YES, Talk, facts, intent, named
from tests.scripted import tool_call

ME = Person(person_id="me", name_hi="कमला देवी", name_en="Kamla Devi", used=True)


async def test_the_welcome_greets_by_name_and_ends_with_a_question() -> None:
    t = await named()

    greeting = t.last()
    assert greeting["kind"] == "greeting"
    assert "कमला देवी जी" in greeting["hi"]
    assert greeting["hi"].endswith("?") and greeting["en"].endswith("?")


async def test_e_welcome_01_life_facts_go_straight_to_a_readback() -> None:
    t = await named()
    await t.turn(facts(marital_status="widow", other_pension=False))

    assert t.state == "intake.readback"
    assert t.session.pending == {"marital_status": "widow", "other_pension": False}


async def test_e_welcome_02_a_vague_need_starts_intake_without_asking_which_pension() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension", "up_widow_pension"]))

    assert t.state == "intake.ask"
    said = t.last()["hi"]
    assert said.startswith("ज़रूर। पहले आपके बारे में थोड़ा जान लूँ।")
    assert "कौन सी पेंशन" not in said


async def test_e_welcome_03_a_named_scheme_narrows_the_questions() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension"]))
    await t.talk(
        facts(age=64), YES, facts(area_type="rural"), YES, facts(annual_income=30_000), YES
    )
    await t.turn(facts(other_pension=False))
    await t.turn(YES)

    asked = {p.get("field") for p in t.said(t.all_events) if p["state"] == "intake.ask"}
    assert "gender" not in asked and "marital_status" not in asked
    result = t.of_type("eligibility.result")[-1]
    assert [r["scheme_id"] for r in result.payload["results"]] == ["up_old_age_pension"]


async def test_e_welcome_03_the_income_certificate_has_no_eligibility_questions() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["up_income_certificate"]))

    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == "up_income_certificate"
    assert not t.of_type("eligibility.result")


async def test_e_welcome_03_the_ration_cards_21_questions_are_not_asked_in_intake() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["up_ration_card"]))

    asked = [p for p in t.said(t.all_events) if p["state"] == "intake.ask"]
    assert asked == []


async def test_e_welcome_04_an_unsupported_scheme_names_the_seva_kendra_and_the_three() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["unsupported"]))

    assert t.state == "welcome.greet"
    said = t.last()["hi"]
    assert "सेवा केंद्र" in said and "राशन कार्ड" in said


async def test_e_welcome_04_an_unknown_scheme_id_is_rejected_and_retried() -> None:
    t = await named()
    t.model.replies.append(intent("apply", scheme_focus=["ayushman"]))
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension"]))

    assert t.of_type("tool.rejected")[-1].payload["reason"] == "not_in_catalog"
    assert t.session.scheme_focus == ["up_old_age_pension"]


async def test_e_welcome_05_status_with_no_application_offers_a_new_form() -> None:
    t = await named()
    await t.turn(intent("track"))

    assert "कोई फ़ॉर्म नहीं भरा गया" in t.last()["hi"]
    assert t.last()["expects"] == "yes_no"
    await t.turn(YES)
    assert t.state == "intake.ask"


async def test_e_welcome_06_a_returning_user_hears_the_status_first() -> None:
    work = OpenWork(person=ME, scheme_id="up_widow_pension", status="review")
    t = Talk(people=[ME], work=work)
    await t.start()

    assert t.state == "welcome.greet"
    assert "विधवा पेंशन का फ़ॉर्म जाँच पर है" in t.last()["hi"]
    assert t.last()["expects"] == "open"


async def test_e_welcome_07_no_to_resuming_reads_confirmed_facts_back_once() -> None:
    mother = Person(
        person_id="maa",
        name_hi="शांति",
        name_en="Shanti",
        relation="mother",
        is_self=False,
        used=True,
    )
    t = Talk(people=[ME, mother])
    await t.start()
    await t.talk(tool_call("pick_person", ordinal=1), YES, facts(age=64), YES)
    await t.turn(intent("switch_person"))
    await t.talk(tool_call("pick_person", ordinal=1), YES)

    assert t.last()["hi"].startswith("पिछली बार हम")
    await t.turn(NO)
    assert t.last()["hi"].startswith("ठीक है, नए सिरे से शुरू करते हैं।")
    assert t.session.pending == {"age": 64}
    assert t.session.confirmed == {}


async def test_e_welcome_08_only_namaste_greets_back_and_is_not_a_miss() -> None:
    t = await named()
    await t.turn(tool_call("say", text_hi="नमस्ते", purpose="greet"))

    assert t.session.misses == 0
    assert "जैसे: मुझे पेंशन चाहिए" in t.last()["hi"]


async def test_e_welcome_09_three_silences_offer_numbered_choices() -> None:
    t = await named()
    calls = len(t.model.calls)
    for _ in range(3):
        await t.turn(None, text="")

    assert len(t.model.calls) == calls
    assert t.last()["hi"].startswith("1. योजना ढूँढनी है।")
    assert t.last()["expects"] == "choice"


async def test_e_welcome_09_three_unclear_answers_also_reach_the_menu() -> None:
    t = await named()
    await t.talk(UNCLEAR, UNCLEAR, UNCLEAR)

    assert t.last()["hi"].startswith("1. योजना ढूँढनी है।")


async def test_e_welcome_10_two_needs_are_both_kept_in_focus() -> None:
    t = await named()
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension", "up_ration_card"]))

    assert t.session.scheme_focus == ["up_old_age_pension", "up_ration_card"]
    assert t.last()["field"] == "age"


async def test_a_scheme_named_with_facts_sets_the_focus_too() -> None:
    t = await named()
    await t.turn(facts(scheme_focus="up_widow_pension", marital_status="widow"))

    assert t.session.scheme_focus == ["up_widow_pension"]
    assert t.session.pending == {"marital_status": "widow"}


async def test_complaints_are_sent_to_the_seva_kendra_for_now() -> None:
    t = await named()
    await t.turn(intent("complain"))

    assert "सेवा केंद्र" in t.last()["hi"]
    assert t.state == "welcome.greet"


async def test_the_welcome_card_lists_only_catalog_keys_with_their_choices() -> None:
    t = await named()
    await t.turn(facts(marital_status="widow", gender="female", other_pension=False))

    card = t.model.calls[-1][0].content
    assert "Use ONLY these keys" in card
    assert "- marital_status: choice (married | widow | widower | single | separated)" in card
    assert '"Koi pension\n  milti" is a fact' not in card
    assert "is a fact (other_pension false), not a request" in card
