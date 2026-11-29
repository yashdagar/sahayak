import json
import re

from tests.flow import KAMLA_NAME, NO, YES, Talk, facts, intent
from tests.form_talk import (
    ACCOUNT,
    ADDRESS,
    MOBILE,
    MOBILE_WORDS,
    application,
    at_consent,
    at_form,
    fill_old_age,
    through_review,
    typed,
)
from tests.scheme_talk import AAP_BATAO, CERTIFICATE, OLD_AGE, WIDOW_64
from tests.scripted import tool_call

REFERENCE = re.compile(r"SHY \d{4} \d{4} \d{4}")


async def test_e_consent_01_a_yes_submits_and_reads_the_receipt() -> None:
    t = await at_consent()
    assert t.last()["hi"].startswith("क्या मैं यह फ़ॉर्म वृद्धावस्था पेंशन के लिए भेज दूँ?")
    await t.turn(tool_call("confirm", answer="yes"), text="haan, bhej do")

    consented = t.of_type("form.consented")[-1].payload
    assert consented["speaker"] == "self" and len(consented["form_hash"]) == 64
    assert application(t).status == "submitted"
    receipt = t.last()
    assert REFERENCE.search(receipt["hi"])
    assert "ज़िला समाज कल्याण अधिकारी" in receipt["hi"]
    assert "बैंक खाते में आएगी" in receipt["hi"]
    assert t.state == "submit.done"


async def test_e_consent_03_ek_baar_aur_sunao_reads_the_form_again_then_asks_again() -> None:
    t = await at_consent()
    await t.turn(intent("repeat"), text="ek baar aur sunao")

    assert t.state == "form.review"
    await through_review(t)
    assert t.state == "submit.consent"
    assert not t.of_type("form.submitted")


async def test_e_consent_04_no_keeps_the_form_saved_and_waits() -> None:
    t = await at_consent()
    await t.turn(NO)

    assert t.state == "paused" and t.session.return_to == "submit.consent"
    assert "फ़ॉर्म सेव है" in t.last()["hi"]
    assert application(t).status == "review"


async def test_e_consent_05_a_model_yes_to_unclear_speech_never_submits() -> None:
    t = await at_consent()
    t.model.replies.append(tool_call("confirm", answer="yes"))
    await t.turn(json.dumps({"means": "unclear"}), text="bete se pooch ke batati hoon")

    assert not t.of_type("form.submitted")
    assert t.state == "submit.consent" and t.last()["expects"] == "yes_no"


async def test_e_consent_07_a_relative_saying_haan_is_recorded_as_the_speaker() -> None:
    t = await at_consent()
    assert t.stored.session.subject is not None
    t.stored.session.subject.is_self = False
    await t.turn(YES)

    assert t.of_type("form.consented")[-1].payload["speaker"] == "relative"
    assert application(t).consent.speaker == "relative"


async def test_e_done_01_the_number_is_said_again_and_a_second_yes_sends_nothing() -> None:
    t = await at_consent()
    await t.turn(YES)
    first = REFERENCE.search(t.last()["hi"])
    await t.turn(intent("repeat"), text="number phir se bolo")

    assert first is not None and first.group(0) in t.last()["hi"]
    await t.turn(tool_call("say", text_hi="धन्यवाद", purpose="clarify"), text="haan theek hai")
    assert len(t.of_type("form.submitted")) == 1
    assert t.state == "done"


async def test_kamla_with_a_certificate_goes_from_the_plan_to_a_submitted_pension() -> None:
    t = await at_form()
    await fill_old_age(t)
    await through_review(t)
    await t.talk(YES, YES)

    state = application(t)
    assert state.scheme_id == OLD_AGE and state.status == "submitted"
    assert state.declaration is not None and state.consent is not None
    assert state.values["bank_account_number"] == ACCOUNT
    assert all("expects" in p for p in t.said(t.all_events))
    trail = {p["state"] for p in t.said(t.all_events)}
    assert {"form.ask", "form.readback", "form.review", "form.declare", "submit.consent"} <= trail


async def test_kamla_without_a_certificate_submits_it_and_hears_the_pension_waits() -> None:
    t = Talk()
    await t.start()
    await t.talk(YES, KAMLA_NAME, YES)
    await t.turn(WIDOW_64, text="pati guzar gaye, koi pension nahi milti")
    await t.talk(YES, facts(age=64), YES, facts(area_type="rural"), YES)
    await t.talk(facts(annual_income=30_000), YES)
    await t.turn(AAP_BATAO, text="aap hi batao")
    await t.talk(YES, NO, YES)

    assert application(t).scheme_id == CERTIFICATE
    assert application(t).values["household_annual_income"] == 30_000
    await t.talk(facts(father_name_hi="रामलाल"), YES, ADDRESS, YES)
    await t.talk(facts(certificate_purpose="पेंशन के लिए"), YES)
    await typed(t, MOBILE_WORDS)
    await t.turn(YES)
    first = len(t.said(t.all_events))
    await through_review(t)
    review = " ".join(p["hi"] for p in t.said(t.all_events)[first:-1])
    assert "साल के 30,000 रुपये" in review and "30000" not in review
    assert "30,000 रुपये" in t.last()["hi"]
    await t.talk(YES, YES)

    assert application(t).status == "submitted"
    receipt = t.last()["hi"]
    assert "लेखपाल" in receipt and "तहसील की ओर से इसकी जाँच होगी" in receipt
    assert "पेंशन का फ़ॉर्म आय प्रमाण पत्र मिलने के बाद भरेंगे" in receipt
    assert "पक्का नहीं" in receipt
    assert [x.status for x in t.session.tasks] == ["done", "waiting"]


async def test_an_account_number_never_appears_in_events_logs_model_input_or_state(
    log_lines: list[str],
) -> None:
    t = await at_form()
    await t.talk(facts(father_name_hi="रामलाल"), YES, ADDRESS, YES)
    await t.turn(facts(bank_name="SBI"), text=f"SBI, khata {ACCOUNT}")
    await t.turn(YES)
    await typed(t, "SBIN0001234")
    await t.turn(YES)
    await typed(t, " ".join(ACCOUNT))
    await t.turn(YES)
    await typed(t, MOBILE_WORDS)
    await t.turn(YES)
    await through_review(t)
    await t.talk(YES, YES)

    assert application(t).values["bank_account_number"] == ACCOUNT
    events = json.dumps([e.payload for e in t.all_events], ensure_ascii=False)
    sent = json.dumps([[m.content for m in call] for call in t.model.calls], ensure_ascii=False)
    spoken = " ".join(f"{p['hi']} {p['en']}" for p in t.said(t.all_events))
    for text in (events, sent, spoken, " ".join(log_lines), t.stored.model_dump_json()):
        assert ACCOUNT not in text
        assert ACCOUNT not in text.replace(" ", "")
    assert MOBILE not in sent and "SBIN0001234" not in sent
    assert "[number]" in sent
