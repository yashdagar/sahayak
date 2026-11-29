import json

from tests.flow import NO, YES, Talk, facts
from tests.scheme_talk import (
    AAP_BATAO,
    CERTIFICATE,
    INCOME_UNKNOWN,
    KAMLA,
    OLD_AGE,
    TWELVE_DIGITS,
    WIDOW_64,
    at_plan,
    choose,
    spoken,
    talk,
)
from tests.scripted import tool_call


async def test_with_a_certificate_the_pension_application_opens() -> None:
    t = await at_plan()
    await t.turn(YES)

    assert t.applications.started == [OLD_AGE]
    assert t.of_type("form.opened")[0].payload["scheme_id"] == OLD_AGE
    assert t.state == "form.ask"
    assert "फ़ॉर्म खुल गया है" in t.last()["hi"]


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

    assert t.state == "form.ask"
    assert t.session.chosen_scheme == OLD_AGE
    assert [x.status for x in t.session.tasks] == ["active", "waiting"]
    assert t.applications.started == [CERTIFICATE]
    assert all("expects" in p for p in t.said(t.all_events))
    trail = [p["state"] for p in t.said(t.all_events)]
    for state in ("scheme.choose", "scheme.confirm", "plan.prerequisites", "form.ask"):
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
    assert t.state == "form.ask"
    assert "फ़ॉर्म नहीं खुल पाया" not in spoken(t)
