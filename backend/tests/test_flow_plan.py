import json

from sahayak.agents.session import Stored
from tests.flow import NO, YES, Talk, facts, intent
from tests.scheme_talk import (
    AAP_BATAO,
    CERTIFICATE,
    INCOME_UNKNOWN,
    KAMLA,
    OLD_AGE,
    RATION,
    TWELVE_DIGITS,
    WIDOW,
    WIDOW_64,
    at_plan,
    choose,
    spoken,
    talk,
)
from tests.scripted import tool_call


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


async def test_tasks_survive_a_json_round_trip() -> None:
    t = await at_plan()
    await t.talk(NO, YES)

    restored = Stored.model_validate(json.loads(t.stored.model_dump_json()))
    assert restored.session.tasks == t.session.tasks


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


async def test_a_certificate_in_hand_with_the_income_unknown_asks_its_value_then_opens() -> None:
    t = await talk(*KAMLA[:6], INCOME_UNKNOWN)
    await t.talk(choose(ordinal=1), YES, YES)

    assert t.state == "intake.ask"
    assert t.session.asking == "annual_income"
    said = t.last()["hi"]
    assert said.startswith("ठीक है। आय प्रमाण पत्र देखकर बताइए।")
    assert said.count("?") == 1
    await t.talk(facts(annual_income=40_000), YES)

    assert t.applications.started == [OLD_AGE]
    assert t.state == "done"
    assert "फ़ॉर्म नहीं खुल पाया" not in spoken(t)


async def test_a_certificate_over_the_limit_says_why_and_offers_what_still_fits() -> None:
    t = await talk(*KAMLA[:6], INCOME_UNKNOWN)
    await t.talk(choose(ordinal=1), YES, YES, facts(annual_income=60_000), YES)

    assert t.applications.started == []
    assert t.session.chosen_scheme is None
    assert t.state == "scheme.confirm"
    assert t.session.scheme_candidate == WIDOW
    said = t.last()["hi"]
    assert "46,080" in said and "विधवा पेंशन" in said


async def test_the_english_plan_line_says_a_certificate() -> None:
    t = await at_plan()

    assert "needs a UP income certificate from the tehsil" in t.last()["en"]
