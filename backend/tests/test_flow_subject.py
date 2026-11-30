"""SUBJECT states, and #25's name-first behaviour ported to the tool pipeline."""

from sahayak.agents.session import Person, Saved
from tests.flow import KAMLA_NAME, YES, Talk, facts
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


def name(hi: str, en: str) -> str:
    return facts(full_name_hi=hi, full_name_en=en)


def pick(**args: object) -> str:
    return tool_call("pick_person", **args)


async def started(**kw: object) -> Talk:
    t = Talk(**kw)  # type: ignore[arg-type]
    await t.start()
    return t


# ported from tests/test_dialog.py


async def test_the_name_is_read_back_in_devanagari_and_latin_before_it_is_kept() -> None:
    t = await started()
    await t.talk(YES, KAMLA_NAME)

    assert t.stored.phase == "readback"
    assert t.session.candidate is not None and t.session.candidate.name_hi is None
    assert t.last()["hi"] == "मैंने समझा: आपका नाम कमला देवी है। क्या यह सही है?"
    assert t.last()["en"] == "I understood: your name is Kamla Devi. Is that right?"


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


async def test_e_subject_06_stored_details_are_not_spoken_or_sent_before_confirmation() -> None:
    t = await started(people=[SELF, MOTHER])
    t.stored.session.saved["maa"] = Saved(confirmed={"age": 70})
    await t.turn(pick(relation="mother"))

    assert t.state == "subject.confirm"
    assert "70" not in t.last()["hi"]
    system = t.model.calls[-1][0].content
    assert "KNOWN FACTS: none yet" in system
    assert "SESSION IS FOR: not chosen yet" in system


async def test_a_name_the_user_never_said_is_not_taken_from_an_answer_to_something_else() -> None:
    t = await started(people=[])
    await t.turn(YES)
    await t.turn(name("रामवती", "Ramwati"), text="nahi, koi pension nahi milti")

    assert t.state == "subject.new"
    assert t.session.pending == {}
    assert t.of_type("guard.rejected")[-1].payload["problems"] == ["the name was not said"]


async def test_a_hindi_name_with_a_conjunct_is_kept_when_the_model_spells_it_another_way() -> None:
    t = await started(people=[])
    await t.turn(YES)
    await t.turn(name("ज्ञानवती", "Gyanwati"), text="ज्ञानवती")

    assert t.state == "subject.new"
    assert t.session.pending == {"full_name_hi": "ज्ञानवती", "full_name_en": "Gyanwati"}
    assert not t.of_type("guard.rejected")


async def test_the_hindi_name_read_back_is_the_one_the_person_said_not_the_models_spelling() -> (
    None
):
    t = await started(people=[])
    await t.turn(YES)
    await t.turn(name("लकृशी", "Lakshmi"), text="मेरा नाम लक्ष्मी है")

    assert t.session.pending == {"full_name_hi": "लक्ष्मी", "full_name_en": "Lakshmi"}
    assert "लक्ष्मी" in t.last()["hi"]
