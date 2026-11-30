from sahayak.knowledge.retrieve import load, retrieve, section
from tests.form_talk import asked, at_form
from tests.scheme_talk import OLD_AGE, WIDOW, at_choice
from tests.scripted import tool_call


def question(text: str, scheme: str = OLD_AGE, topic: str = "other") -> str:
    return tool_call("answer_about_scheme", scheme_id=scheme, question=text, topic=topic)


def test_every_scheme_has_a_pack_of_answers_in_both_languages() -> None:
    assert set(load()) == {
        "up_old_age_pension",
        "up_widow_pension",
        "up_income_certificate",
        "up_ration_card",
    }
    for sections in load().values():
        assert all(s.hi and s.en for s in sections)


def test_a_question_finds_the_section_about_it() -> None:
    found = retrieve(OLD_AGE, "kagaz kaun se chahiye")

    assert found is not None and found.key == "documents"


def test_a_question_with_no_matching_words_finds_nothing() -> None:
    assert retrieve(OLD_AGE, "xyzzy plugh") is None


def test_the_old_age_pension_answer_says_one_thousand_rupees() -> None:
    found = section(OLD_AGE, "benefit")

    assert found is not None and "1,000" in found.en


async def test_e_global_05_a_scheme_question_is_answered_then_the_question_comes_back() -> None:
    t = await at_form()
    pending = asked(t)
    await t.turn(question("kagaz kaun se chahiye"), text="kagaz kaun se chahiye")

    said = t.last()
    assert "Aadhaar" in said["en"]
    assert asked(t) == pending
    assert said["field"] == pending


async def test_the_answer_and_the_question_that_follows_are_separate_paragraphs() -> None:
    t = await at_form()
    pending = asked(t)
    await t.turn(question("kagaz kaun se chahiye"), text="kagaz kaun se chahiye")

    answer_part, question_part = t.last()["en"].split("\n\n")
    assert "Aadhaar" in answer_part
    assert asked(t) == pending
    assert question_part


async def test_a_question_the_pack_cannot_answer_points_to_the_office() -> None:
    t = await at_choice()
    await t.turn(question("xyzzy plugh"), text="xyzzy plugh")

    assert "not sure" in t.last()["en"]
    assert t.of_type("scheme.answered.not_in_kb")


async def test_a_widow_pension_question_uses_the_widow_pack() -> None:
    t = await at_choice()
    await t.turn(question("kahan jana hoga", scheme=WIDOW), text="kahan jana hoga")

    assert "Probation" in t.last()["en"]


async def test_a_benefit_question_at_the_confirm_step_is_not_said_twice() -> None:
    t = await at_choice()
    await t.turn(tool_call("choose_scheme", scheme_id=WIDOW))
    await t.turn(question("kitna paisa milega", WIDOW, "benefit"), text="kitna paisa milega")

    said = t.last()["en"]
    assert said.count("paid every month") == 1
    assert said.endswith("Shall we fill in its form?")


async def test_asking_for_details_gives_the_overview_not_one_line() -> None:
    t = await at_choice()
    await t.turn(tool_call("choose_scheme", scheme_id=WIDOW))
    await t.turn(question("pension ki details batao", WIDOW), text="pension ki details batao")

    said = t.last()["en"]
    assert "husband has died" in said
    assert said.endswith("Shall we fill in its form?")


def test_a_question_about_income_finds_the_limit_for_each_pension() -> None:
    old = retrieve(OLD_AGE, "income limit kitni hai")
    widow = retrieve(WIDOW, "income limit kitni hai")

    assert old is not None and "46,080" in old.en
    assert widow is not None and "2,00,000" in widow.en


def test_a_question_about_a_bribe_finds_that_applying_is_free() -> None:
    found = retrieve(WIDOW, "koi rishwat maange to")

    assert found is not None and found.key == "fee"


def test_a_question_about_remarriage_is_answered_for_the_widow_pension() -> None:
    found = retrieve(WIDOW, "shadi dobara kar lu to")

    assert found is not None and found.key == "remarriage"


def test_each_pension_pack_covers_the_same_everyday_questions() -> None:
    needed = {"overview", "benefit", "who", "documents", "apply", "income", "age", "fee", "bank"}

    for scheme in (OLD_AGE, WIDOW):
        assert needed <= {s.key for s in load()[scheme]}
