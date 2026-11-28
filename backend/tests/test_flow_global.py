"""GLOBAL edge cases on the live states, and the PAUSED, HELP and cancel overlays."""

import re

from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from tests.flow import UNCLEAR, YES, Talk, facts, intent, named
from tests.scripted import ScriptedModel, tool_call

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")
OPENING = facts(marital_status="widow", gender="female", other_pension=False)


async def at_age_question() -> Talk:
    t = await named()
    await t.talk(OPENING, YES)
    assert t.last()["field"] == "age"
    return t


async def test_e_global_01_silence_climbs_the_reask_ladder_without_advancing() -> None:
    t = await at_age_question()
    calls = len(t.model.calls)

    await t.turn(None, text="")
    assert t.last()["hi"] == "कुछ सुनाई नहीं दिया, फिर से बोलिए।"
    await t.turn(None, text="  ")
    assert "जैसे बोलिए: मेरी उम्र 64 साल है।" in t.last()["hi"]
    await t.turn(None, text="")
    assert t.last()["hi"].startswith("नीचे कीपैड पर नंबर लिख दीजिए।")
    assert t.last()["expects"] == "number"
    assert len(t.model.calls) == calls
    assert t.state == "intake.ask" and t.session.asking == "age"


async def test_e_global_01_low_speech_confidence_is_treated_as_silence() -> None:
    t = await at_age_question()
    await t.turn(None, text="chausath", stt_confidence=0.5)

    assert t.of_type("agent.reask")[-1].payload["reason"] == "low_confidence"
    assert t.last()["hi"] == "कुछ सुनाई नहीं दिया, फिर से बोलिए।"


async def test_e_global_03_noise_is_a_redirect_and_a_miss() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="kuch aur", purpose="redirect"))

    assert t.session.misses == 1


async def test_e_global_04_off_topic_gets_the_template_and_the_same_question() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="mausam achha hai", purpose="redirect"))

    assert t.last()["hi"] == "मैं सिर्फ़ सरकारी योजना में मदद करता हूँ। आपकी उम्र कितनी है?"


async def test_e_global_05_a_scheme_question_is_answered_from_a_template_until_know_lands() -> None:
    t = await at_age_question()
    await t.turn(
        tool_call("answer_about_scheme", scheme_id="up_old_age_pension", question="kitni milti hai")
    )

    assert t.last()["hi"].startswith("यह जानकारी मेरे पास नहीं है।")
    assert t.last()["hi"].endswith("आपकी उम्र कितनी है?")


async def test_e_global_11_a_disallowed_tool_is_rejected_and_never_runs() -> None:
    t = await at_age_question()
    t.model.replies.append(tool_call("confirm", answer="yes"))
    await t.turn(facts(age=64))

    assert t.of_type("tool.rejected")[-1].payload == {
        "state": "intake.ask",
        "tool": "confirm",
        "reason": "not_allowed",
        "attempt": 1,
    }
    assert t.session.pending == {"age": 64}


async def test_e_global_11_after_two_bad_replies_the_user_hears_a_clarify() -> None:
    t = await at_age_question()
    t.model.replies.append("not json")
    await t.turn("also not json")

    assert t.last()["kind"] == "clarify"
    assert t.session.misses == 1


async def test_e_global_14_peeche_puts_the_last_fact_back_for_readback() -> None:
    t = await at_age_question()
    await t.talk(facts(age=64), YES, intent("undo"))

    assert "age" not in t.session.confirmed
    assert t.session.pending == {"age": 64}
    assert t.state == "intake.readback"
    await t.turn(YES)
    assert t.session.confirmed["age"] == 64


async def test_e_global_14_peeche_with_nothing_confirmed_says_so() -> None:
    t = await named()
    await t.turn(intent("undo"))

    assert t.last()["hi"].startswith("अभी पीछे जाने के लिए कुछ नहीं है।")


async def test_e_global_15_frustration_reassures_and_never_ends() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="koi baat nahi", purpose="reassure"))

    said = t.last()["hi"]
    assert "सेवा केंद्र" in said and said.endswith("आपकी उम्र कितनी है?")
    assert t.state == "intake.ask"
    assert t.session.misses == 0


async def test_e_global_16_tum_insaan_ho_is_answered_honestly() -> None:
    t = await at_age_question()
    await t.turn(intent("identity"))

    assert t.last()["hi"].startswith("मैं एक कंप्यूटर सहायक हूँ।")
    assert t.last()["hi"].endswith("आपकी उम्र कितनी है?")


async def test_e_global_18_three_misses_switch_to_the_fallback_and_offer_family_help() -> None:
    t = await named()
    await t.talk(facts(age=64), YES, facts(gender="female"), YES)
    assert t.last()["field"] == "area_type"
    await t.talk(UNCLEAR, UNCLEAR, UNCLEAR)

    said = t.last()["hi"]
    assert said.startswith("1. गाँव, 2. शहर")
    assert "परिवार वाले की मदद" in said
    assert t.last()["expects"] == "choice"


async def test_misses_reset_after_a_good_answer() -> None:
    t = await at_age_question()
    await t.talk(UNCLEAR, UNCLEAR, facts(age=64))

    assert t.session.misses == 0


async def test_a_guarded_clarify_speaks_the_models_words() -> None:
    t = await at_age_question()
    await t.turn(
        tool_call(
            "say",
            text_hi="आप अपनी उम्र साल में बताइए?",
            text_en="Please tell me your age in years?",
            purpose="clarify",
        )
    )

    assert t.last()["hi"] == "आप अपनी उम्र साल में बताइए?"
    assert t.last()["en"] == "Please tell me your age in years?"


async def test_a_clarify_without_an_english_line_uses_the_template_pair() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="आप अपनी उम्र साल में बताइए?", purpose="clarify"))

    assert t.last()["hi"] == "माफ़ कीजिए, मैं समझ नहीं पाया। आपकी उम्र कितनी है?"
    assert t.last()["en"] == "Sorry, I did not understand. How old are you?"


async def test_e_global_romanised_hindi_clarify_never_goes_out() -> None:
    t = await at_age_question()
    await t.turn(
        tool_call(
            "say",
            text_hi="Aapko kaun si seva chahiye?",
            text_en="Which service do you need?",
            purpose="clarify",
        )
    )

    assert "not in Devanagari" in t.of_type("guard.rejected")[-1].payload["problems"]
    assert t.last()["hi"] == "माफ़ कीजिए, मैं समझ नहीं पाया। आपकी उम्र कितनी है?"


async def test_a_clarify_that_fails_the_guard_uses_the_template_instead() -> None:
    t = await at_age_question()
    await t.turn(tool_call("say", text_hi="आपको वृद्धावस्था पेंशन मिलेगी", purpose="clarify"))

    assert t.of_type("guard.rejected")
    assert t.last()["hi"] == "माफ़ कीजिए, मैं समझ नहीं पाया। आपकी उम्र कितनी है?"


async def test_llm_provider_switched_is_a_conversation_event() -> None:
    t = await at_age_question()
    groq = ScriptedModel(RateLimited("groq", 5), name="groq")
    gemini = ScriptedModel(facts(age=64), name="gemini")
    t.model = ProviderChain([groq, gemini])  # type: ignore[assignment]
    await t.turn(None)

    switched = t.of_type("llm.provider_switched")
    assert switched[-1].payload == {"from": "groq", "to": "gemini"}


async def test_a_spoken_aadhaar_never_reaches_events_the_model_or_the_session() -> None:
    t = await at_age_question()
    t.model.replies.append(facts(age=64))
    await t.turn(None, text="mera aadhaar 2345 6789 0123 hai, umar 64")
    await t.turn(YES)

    blob = " ".join(str(e.payload) for e in t.all_events)
    sent = " ".join(m.content for call in t.model.calls for m in call)
    assert not TWELVE_DIGITS.search(blob)
    assert not TWELVE_DIGITS.search(sent)
    assert not TWELVE_DIGITS.search(t.stored.model_dump_json())
    assert "[aadhaar]" in sent


# overlays


async def test_ruko_pauses_and_aage_repeats_the_question() -> None:
    t = await at_age_question()
    await t.turn(intent("pause"))

    assert t.state == "paused" and t.stored.phase == "paused"
    assert t.last()["kind"] == "paused"
    await t.turn(intent("resume"))
    assert t.stored.phase == "asking"
    assert t.last()["hi"] == "आपकी उम्र कितनी है?"


async def test_e_paused_02_an_answer_while_paused_resumes_and_is_used() -> None:
    t = await at_age_question()
    await t.talk(intent("pause"), facts(age=64))

    assert t.session.pending == {"age": 64}
    assert t.state == "intake.readback"


async def test_while_paused_the_model_still_sees_the_question_and_its_tools() -> None:
    t = await at_age_question()
    await t.talk(intent("pause"), intent("resume"))

    system = t.model.calls[-1][0].content
    assert "fills these catalog fields" in system
    assert "record_facts" in system and "switch_intent" in system


async def test_band_karo_asks_first_then_cancels_and_later_turns_change_nothing() -> None:
    t = await named()
    await t.turn(OPENING)
    pending = dict(t.session.pending)
    await t.talk(YES, intent("cancel"))

    assert t.last()["hi"] == "क्या सच में बंद करें? अब तक की जानकारी सेव रहेगी।"
    await t.turn(YES)
    assert t.state == "cancelled" and t.stored.phase == "cancelled"
    assert t.last()["kind"] == "cancelled"
    calls = len(t.model.calls)
    await t.turn(None, text="meri umar 64 hai")
    assert t.last()["kind"] == "finished"
    assert len(t.model.calls) == calls
    assert pending.keys() <= t.session.confirmed.keys()


async def test_nahi_to_cancelling_goes_back_to_the_question() -> None:
    t = await at_age_question()
    await t.talk(intent("cancel"), tool_call("confirm", answer="no"))

    assert t.state == "intake.ask"
    assert t.last()["hi"] == "आपकी उम्र कितनी है?"


async def test_help_explains_and_then_routes_like_the_welcome() -> None:
    t = await at_age_question()
    await t.turn(intent("help"))

    assert t.last()["hi"].startswith("मैं तीन काम करता हूँ")
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension"]))
    assert t.state == "intake.ask"


async def test_help_then_aage_returns_to_the_question() -> None:
    t = await at_age_question()
    await t.talk(intent("help"), intent("resume"))

    assert t.state == "intake.ask"
    assert t.last()["hi"] == "आपकी उम्र कितनी है?"


async def test_a_finished_conversation_says_so_without_the_model() -> None:
    t = Talk()
    t.stored.state = "done"
    await t.turn(None, text="haan")

    assert t.last()["kind"] == "finished"
    assert t.model.calls == []
