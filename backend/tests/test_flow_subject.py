"""SUBJECT states, and #25's name-first behaviour ported to the tool pipeline."""

from sahayak.agents.session import Person, Saved
from sahayak.people.directory import OpenWork
from tests.flow import KAMLA_NAME, NO, YES, Talk, correct, facts, intent, named
from tests.scripted import tool_call

MOTHER = Person(
    person_id="maa",
    name_hi="कमला देवी",
    name_en="Kamla Devi",
    relation="mother",
    is_self=False,
    used=True,
)
SELF = Person(
    person_id="me", name_hi="रमेश", name_en="Ramesh", relation="self", is_self=True, used=True
)
SON = Person(
    person_id="beta", name_hi="सुरेश", name_en="Suresh", relation="son", is_self=False, used=True
)
AUNT = Person(
    person_id="mausi",
    name_hi="कमला देवी",
    name_en="Kamla Devi",
    relation="other",
    is_self=False,
    used=True,
)


def name(hi: str, en: str) -> str:
    return facts(full_name_hi=hi, full_name_en=en)


def pick(**args: object) -> str:
    return tool_call("pick_person", **args)


async def started(**kw: object) -> Talk:
    t = Talk(**kw)  # type: ignore[arg-type]
    await t.start()
    return t


# ported from tests/test_dialog.py


async def test_the_greeting_ends_with_a_question_in_both_languages() -> None:
    t = await started()

    greeting = t.last()
    assert greeting["hi"].rstrip().endswith("?")
    assert greeting["en"].rstrip().endswith("?")


async def test_the_conversation_opens_with_a_greeting_in_hindi_and_english() -> None:
    t = await started()

    greeting = t.last()
    assert greeting["kind"] == "greeting"
    assert "सहायक" in greeting["hi"]
    assert "Sahayak" in greeting["en"]


async def test_the_name_is_asked_first_before_any_fact() -> None:
    t = await started()
    await t.turn(YES)

    assert t.state == "subject.new"
    assert t.last()["field"] == "name"
    assert t.last()["hi"].endswith("आपका नाम क्या है?")


async def test_the_name_is_read_back_in_devanagari_and_latin_before_it_is_kept() -> None:
    t = await started()
    await t.talk(YES, KAMLA_NAME)

    assert t.stored.phase == "readback"
    assert t.session.candidate is not None and t.session.candidate.name_hi is None
    assert t.last()["hi"] == "मैंने समझा: आपका नाम कमला देवी है। क्या यह सही है?"
    assert t.last()["en"] == "I understood: your name is Kamla Devi. Is that right?"


async def test_yes_keeps_the_name_and_moves_on() -> None:
    t = await named()

    assert t.session.subject is not None
    assert t.session.subject.name_en == "Kamla Devi"
    assert t.state == "welcome.greet"


async def test_a_wrong_name_is_asked_again_slowly() -> None:
    t = await started()
    await t.talk(YES, name("कमल", "Kamal"), NO)

    assert t.session.pending == {}
    assert t.state == "subject.new"
    assert "धीरे-धीरे" in t.last()["hi"]


async def test_a_second_wrong_name_asks_to_spell_it_or_type_it() -> None:
    t = await started()
    await t.talk(YES, name("कमल", "Kamal"), NO, name("कोमल", "Komal"), NO)

    assert "एक-एक अक्षर" in t.last()["hi"]
    assert "type it below" in t.last()["en"]


async def test_a_corrected_name_in_the_same_breath_is_read_back_again() -> None:
    t = await started()
    await t.talk(
        YES,
        name("कमल", "Kamal"),
        correct("no", full_name_hi="कमला", full_name_en="Kamla"),
    )

    assert t.session.pending == {"full_name_hi": "कमला", "full_name_en": "Kamla"}
    assert "कमला" in t.last()["hi"]


async def test_the_confirmed_name_is_part_of_the_profile_update() -> None:
    t = await named()

    update = t.of_type("profile.updated")[-1]
    assert update.payload["profile"]["name"] == {"hi": "कमला देवी", "en": "Kamla Devi"}


async def test_a_name_with_digits_is_never_kept() -> None:
    t = await started()
    await t.talk(YES, name("कमला 2", "Kamla 2"))

    assert t.session.pending == {}
    assert t.last()["kind"] == "clarify"


async def test_the_self_person_is_saved_with_both_scripts() -> None:
    t = await named()

    me = t.people.known[0]
    assert (me.name_hi, me.name_en, me.used) == ("कमला देवी", "Kamla Devi", True)


async def test_a_returning_person_is_offered_in_the_list_with_someone_new() -> None:
    t = await started(people=[SELF])

    assert t.state == "subject.choose"
    options = t.last()["options"]
    assert "रमेश" in options[0]["hi"]
    assert options[-1].get("new") is True


# SUBJECT edge cases


async def test_e_subject_01_a_son_applies_for_his_mother() -> None:
    t = await started()
    await t.talk(pick(relation="mother"), name("कमला देवी", "Kamla Devi"), YES)

    assert t.session.subject is not None
    assert t.session.subject.relation == "mother"
    assert not t.session.subject.is_self
    await t.turn(facts(age=70))
    assert "उनकी उम्र 70 साल है" in t.last()["hi"]
    assert "their" in t.last()["en"] or "they" in t.last()["en"]


async def test_e_subject_01_someone_else_without_a_relation_is_asked_for_it() -> None:
    t = await started()
    await t.talk(NO, name("कमला देवी", "Kamla Devi"), YES)

    assert t.last()["field"] == "relation"
    await t.turn(pick(relation="mother"))
    assert t.session.subject is not None and t.session.subject.relation == "mother"


async def test_e_subject_02_two_people_with_one_name_are_told_apart_by_relation() -> None:
    t = await started(people=[SELF, MOTHER, AUNT])

    assert t.state == "subject.choose"
    await t.turn(pick(name="Kamla Devi"))
    assert t.state == "subject.disambiguate"
    said = t.last()["hi"]
    assert "माँ" in said and "रिश्तेदार" in said
    await t.turn(pick(ordinal=1))
    assert t.state == "subject.confirm"
    await t.turn(YES)
    assert t.session.subject is not None and t.session.subject.person_id == "maa"


async def test_e_subject_02_choosing_never_uses_mobile_or_ids() -> None:
    t = await started(people=[SELF, MOTHER, SON])

    card = t.machine.registry.get("subject.choose")
    text = card.state_card(t.context("x"))  # type: ignore[attr-defined]
    assert "mobile" not in text.lower() and "aadhaar" not in text.lower()


async def test_e_subject_03_someone_elses_income_is_not_saved_on_the_subject() -> None:
    t = await named()
    await t.turn(facts(about="member:beta", annual_income=8000))

    assert t.session.pending == {}
    assert "annual_income" not in t.session.confirmed
    assert t.last()["kind"] == "clarify"


async def test_e_subject_04_switching_person_saves_the_task_and_names_it() -> None:
    t = await started(people=[SELF, MOTHER])
    await t.talk(pick(ordinal=1), YES, facts(age=40), YES)
    await t.turn(intent("switch_person"))

    assert t.state == "subject.choose"
    assert any("रमेश जी की जानकारी सेव है" in p["hi"] for p in t.said())
    assert t.session.subject is None
    assert t.session.saved["me"].confirmed == {"age": 40}
    await t.talk(pick(ordinal=1), YES)
    assert t.session.confirmed == {"age": 40}
    assert t.last()["hi"].startswith("पिछली बार हम")


async def test_e_subject_05_a_name_outside_the_three_shown_is_still_found() -> None:
    fourth = Person(
        person_id="p4", name_hi="गीता", name_en="Geeta", relation="other", is_self=False, used=True
    )
    t = await started(people=[SELF, MOTHER, SON, fourth])
    await t.turn(pick(name="Geeta"))

    assert t.state == "subject.confirm"
    assert t.session.candidate is not None and t.session.candidate.person_id == "p4"


async def test_e_subject_06_stored_details_are_not_spoken_or_sent_before_confirmation() -> None:
    t = await started(people=[SELF, MOTHER])
    t.stored.session.saved["maa"] = Saved(confirmed={"age": 70})
    await t.turn(pick(relation="mother"))

    assert t.state == "subject.confirm"
    assert "70" not in t.last()["hi"]
    system = t.model.calls[-1][0].content
    assert "KNOWN FACTS: none yet" in system
    assert "SESSION IS FOR: not chosen yet" in system


async def test_open_work_is_offered_first() -> None:
    work = OpenWork(person=MOTHER, scheme_id="up_widow_pension", status="review")
    t = await started(people=[SELF, MOTHER], work=work)

    assert t.state == "subject.offer_open_work"
    assert "अधूरा" in t.last()["hi"]
    await t.talk(YES, YES)
    assert t.session.subject is not None and t.session.subject.person_id == "maa"
    assert "जाँच" in t.last()["hi"]


async def test_koi_aur_starts_a_new_person() -> None:
    t = await started(people=[SELF, MOTHER])
    await t.turn(pick(ordinal=3))

    assert t.state == "subject.new"
    assert t.last()["hi"] == "उनका नाम क्या है?"
