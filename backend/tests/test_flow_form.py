from tests.flow import YES, Talk, correct, facts, intent
from tests.form_talk import (
    ACCOUNT,
    ADDRESS,
    IFSC,
    MOBILE,
    MOBILE_WORDS,
    application,
    asked,
    at_form,
    at_review,
    through_review,
    typed,
)
from tests.scripted import tool_call

AADHAAR_LIKE = "234567890124"


async def until(t: Talk, key: str) -> None:
    """Answer the form in order until it asks `key`."""
    answers = {
        "father_name_hi": [facts(father_name_hi="रामलाल"), YES],
        "village": [ADDRESS, YES],
        "bank_name": [facts(bank_name="State Bank of India"), YES],
    }
    while asked(t) != key:
        field = asked(t)
        if field == "ifsc":
            await typed(t, IFSC)
            await t.turn(YES)
        elif field == "bank_account_number":
            await typed(t, ACCOUNT)
            await t.turn(YES)
        else:
            await t.talk(*answers[str(field)])


async def test_facts_confirmed_earlier_fill_the_form_and_are_not_asked_again() -> None:
    t = await at_form()

    filled = {e.payload["field"]: e.payload["source"] for e in t.of_type("form.field_filled")}
    assert filled == {
        "full_name_hi": "profile",
        "full_name_en": "profile",
        "gender": "profile",
        "age": "profile",
        "annual_income": "profile",
        "other_pension": "profile",
        "area_type": "profile",
    }
    question = t.last()
    assert question["state"] == "form.ask" and question["field"] == "father_name_hi"
    assert question["input"] == {
        "field": "father_name_hi",
        "label_hi": "पिता का नाम (हिन्दी में)",
        "label_en": "Father's name (in Hindi)",
        "type": "text",
        "max_length": 120,
        "masked": False,
    }


async def test_several_fields_in_one_reply_are_read_back_together_three_at_a_time() -> None:
    t = await at_form()
    await until(t, "village")
    await t.turn(
        facts(village="रामपुर", tehsil="फतेहपुर", district="बाराबंकी", bank_name="SBI"),
        text="rampur gaon, fatehpur tehsil, barabanki zila, khata SBI mein",
    )

    readback = t.last()
    assert t.state == "form.readback" and readback["expects"] == "yes_no"
    assert all(word in readback["hi"] for word in ("रामपुर", "फतेहपुर", "बाराबंकी"))
    assert "SBI" not in readback["hi"]
    await t.turn(YES)
    assert t.state == "form.readback" and "SBI" in t.last()["hi"]
    await t.turn(YES)
    assert application(t).values["bank_name"] == "SBI"
    assert asked(t) == "ifsc"


async def test_e_form_01_a_mobile_in_hindi_digit_words_is_read_by_code_in_groups() -> None:
    t = await at_form()
    await until(t, "mobile")
    calls = len(t.model.calls)
    assert t.last()["expects"] == "number" and t.last()["input"]["max_length"] == 10
    await typed(t, MOBILE_WORDS)

    assert len(t.model.calls) == calls
    assert t.state == "form.readback"
    assert "98765 43210" in t.last()["hi"] and "संदेश" in t.last()["hi"]
    await t.turn(YES)
    assert application(t).values["mobile"] == MOBILE
    assert t.state == "form.review"


async def test_e_form_02_a_short_mobile_is_asked_again_with_the_digits_counted() -> None:
    t = await at_form()
    await until(t, "mobile")
    await typed(t, "98765 4321")

    assert t.state == "form.ask"
    assert t.last()["hi"].startswith("यह 9 अंक हैं।")
    assert "mobile" not in application(t).values


async def test_e_form_04_no_phone_offers_a_family_number_then_holds_the_form() -> None:
    t = await at_form()
    await until(t, "mobile")
    await t.turn(facts(unknown=("mobile",)), text="mere paas phone nahi hai")

    assert t.state == "form.ask" and "परिवार वाले का नंबर" in t.last()["hi"]
    await t.turn(facts(unknown=("mobile",)), text="kisi ka nahi hai")

    assert t.state == "paused"
    assert t.session.return_to == "form.ask"
    assert "सेवा केंद्र" in t.last()["hi"]


async def test_a_tapped_choice_is_filled_without_a_readback() -> None:
    t = await at_form()
    t.stored.session.form_field = "social_category"
    calls = len(t.model.calls)
    await t.tap(type="choose", ordinal=4)

    assert len(t.model.calls) == calls
    filled = t.of_type("form.field_filled")[-1].payload
    assert (filled["field"], filled["value"], filled["source"]) == ("social_category", "obc", "tap")
    assert t.state == "form.ask" and asked(t) == "father_name_hi"


async def test_a_typed_ifsc_is_read_by_code_and_a_wrong_one_is_asked_again() -> None:
    t = await at_form()
    await until(t, "ifsc")
    calls = len(t.model.calls)
    await typed(t, "SBIN 12")

    assert t.state == "form.ask" and "चार अक्षर" in t.last()["hi"]
    await typed(t, "s b i n zero zero zero one two three four")

    assert len(t.model.calls) == calls
    assert t.state == "form.readback" and IFSC in t.last()["hi"]


async def test_an_account_number_that_could_be_aadhaar_is_stored_only_after_a_yes() -> None:
    t = await at_form()
    await until(t, "bank_account_number")
    assert t.last()["input"]["masked"] is True and t.last()["expects"] == "number"
    await typed(t, AADHAAR_LIKE)

    assert t.last()["expects"] == "yes_no" and "आधार नहीं" in t.last()["hi"]
    assert "bank_account_number" not in application(t).values
    assert AADHAAR_LIKE not in t.stored.model_dump_json()
    await t.turn(tool_call("confirm", answer="yes"), text="haan khata hi hai")

    assert "bank_account_number" not in application(t).values
    assert asked(t) == "bank_account_number"
    await typed(t, AADHAAR_LIKE)

    assert application(t).values["bank_account_number"] == AADHAAR_LIKE
    assert t.state == "form.readback" and "0124" in t.last()["hi"]


async def test_an_empty_correction_is_allowed_only_on_the_review_for_a_filled_field() -> None:
    t = await at_form()
    await t.turn(facts(father_name_hi="रामलाल"), text="ramlal")
    t.model.replies.append(correct("no", father_name_hi=""))
    await t.turn(YES, text="haan")

    assert t.of_type("tool.rejected")[-1].payload["state"] == "form.readback"
    assert application(t).values["father_name_hi"] == "रामलाल"
    t = await at_review()
    t.model.replies.append(correct("no", gram_panchayat=""))
    await t.turn(YES, text="haan")

    assert t.of_type("tool.rejected")[-1].payload["state"] == "form.review"
    assert t.state == "form.review"


async def test_e_review_01_a_yes_to_every_part_goes_to_the_declaration() -> None:
    t = await at_review()
    parts = []
    while t.state == "form.review":
        parts.append(t.last()["hi"])
        await t.turn(YES)

    assert t.state == "form.declare"
    assert len(parts) == 4
    assert "6535" in parts[2] and ACCOUNT not in " ".join(parts)
    assert "आख़िरी अंक 3210" in parts[3] and MOBILE not in parts[3]
    assert "पोर्टल" in parts[3]


async def test_e_review_02_a_name_is_not_changed_by_voice() -> None:
    t = await at_review()
    await t.turn(correct("no", full_name_hi="कमली देवी"), text="naam galat hai, kamli hai")

    assert t.state == "form.review"
    assert "आधार केंद्र" in t.last()["hi"]
    assert application(t).values["full_name_hi"] == "कमला देवी"


async def test_e_review_04_the_change_action_asks_the_mobile_again_then_returns() -> None:
    t = await at_review()
    await t.tap(type="change", field="mobile")

    assert t.state == "form.ask" and asked(t) == "mobile"
    await typed(t, "9123456780")
    await t.turn(YES)

    assert application(t).values["mobile"] == "9123456780"
    assert t.state == "form.review"


async def test_x_galat_hai_without_a_value_asks_that_field_again() -> None:
    t = await at_review()
    await t.turn(correct("no", father_name_hi=""), text="pita ka naam galat hai")

    assert t.state == "form.ask" and asked(t) == "father_name_hi"
    await t.talk(facts(father_name_hi="रामलखन"), YES)

    assert application(t).values["father_name_hi"] == "रामलखन"
    assert t.state == "form.review"


async def test_a_no_on_a_part_with_several_fields_asks_which_with_options_to_tap() -> None:
    t = await at_review()
    await t.turn(YES)
    await t.turn(tool_call("confirm", answer="no"), text="nahi")

    which = t.last()
    assert which["expects"] == "choice"
    assert [o["field"] for o in which["options"]] == ["area_type", "village", "tehsil", "district"]
    await t.tap(type="choose", ordinal=3)

    assert t.state == "form.ask" and asked(t) == "tehsil"


async def test_e_review_05_poora_form_is_read_in_one_go_with_numbers_masked() -> None:
    t = await at_review()
    await t.turn(intent("repeat"), text="poora form sunaiye")

    said = t.last()["hi"]
    assert said.startswith("फ़ॉर्म में:")
    assert "रामपुर" in said and "6535" in said and ACCOUNT not in said and MOBILE not in said
    await t.turn(YES)
    assert t.state == "form.declare"


async def test_e_declare_01_a_yes_stores_the_declaration_with_its_hash_and_time() -> None:
    t = await at_review()
    await through_review(t)
    assert t.state == "form.declare"
    await t.turn(YES)

    declaration = application(t).declaration
    assert declaration is not None and "दूसरी सरकारी पेंशन" in declaration.text_hi
    assert len(declaration.sha256) == 64 and declaration.at
    assert t.of_type("form.declared")[-1].payload["sha256"] == declaration.sha256
    assert t.state == "submit.consent"


async def test_e_declare_02_another_pension_closes_the_form_and_reruns_the_rules() -> None:
    t = await at_review()
    await through_review(t)
    await t.turn(correct("no", other_pension=True), text="nahi, mujhe pension milti hai")

    assert application(t).status == "cancelled"
    assert t.state == "intake.readback"
    await t.turn(YES)

    statuses = {
        r["scheme_id"]: r["status"] for r in t.of_type("eligibility.result")[-1].payload["results"]
    }
    assert statuses["up_old_age_pension"] == "not_eligible"
    assert not t.of_type("form.submitted")


async def test_e_declare_03_a_scared_reply_is_reassured_and_asked_again() -> None:
    t = await at_review()
    await through_review(t)
    await t.turn(
        tool_call("say", text_hi="डरिए मत।", purpose="reassure"), text="apradh? dar lag raha"
    )

    assert t.state == "form.declare"
    assert t.last()["hi"].startswith("आपने सच बताया है तो कोई दिक्कत नहीं।")
    assert t.last()["hi"].endswith("क्या यह सच है?")


async def test_e_declare_04_a_list_not_understood_is_asked_one_item_at_a_time() -> None:
    t = await at_review()
    await through_review(t)
    await t.turn(tool_call("say", text_hi="समझ नहीं आया?", purpose="clarify"), text="matlab?")

    assert t.last()["hi"].startswith("क्या यह सच है कि कमला देवी को कोई दूसरी")
    await t.turn(YES)
    assert "सारी जानकारी सच" in t.last()["hi"]
    await t.turn(YES)

    assert application(t).declaration is not None
    assert t.state == "submit.consent"


async def test_a_hindi_field_given_in_latin_letters_is_sent_back_for_devanagari() -> None:
    t = await at_form()
    t.model.replies.append(facts(father_name_hi="Ramlal"))
    await t.turn(facts(father_name_hi="रामलाल"), text="pita ji ka naam Ramlal tha")

    assert t.of_type("tool.rejected")[-1].payload["state"] == "form.ask"
    assert "Devanagari" in t.model.calls[-1][-1].content
    assert t.state == "form.readback" and "रामलाल" in t.last()["hi"]


async def test_the_card_names_only_real_keys_for_devanagari() -> None:
    t = await at_form()
    await t.talk(facts(father_name_hi="रामलाल"), YES)
    await t.turn(ADDRESS, text="rampur gaon")

    card = t.model.calls[-1][0].content
    assert "never make up a key" in card
    assert 'in Devanagari: "Ramlal"' not in card
    cards = [call[0].content for call in t.model.calls]
    assert any('Write father_name_hi in Devanagari: "Ramlal"' in c for c in cards)
