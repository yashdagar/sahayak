import json

from tests.flow import UNCLEAR, YES, Talk, facts, intent, named
from tests.scripted import tool_call

NO_ANSWER = tool_call("no_answer")
GREET = tool_call("say", text_hi="नमस्ते जी", purpose="greet")
YASH = facts(full_name_hi="यश", full_name_en="Yash")


async def asked_for_name() -> Talk:
    t = Talk(people=[])
    await t.start()
    await t.turn(YES)
    return t


OKAY = tool_call("say", text_hi="ठीक है", purpose="clarify")


async def not_eligible() -> Talk:
    t = await named()
    await t.talk(facts(age=30, gender="male", marital_status="married", area_type="urban"))
    await t.talk(YES, YES)
    return t


async def back_at_welcome() -> Talk:
    t = await not_eligible()
    t.model.replies.append(OKAY)
    await t.turn(NO_ANSWER, text="theek hai")
    return t


async def test_a_name_the_first_reading_missed_is_found_on_the_second_and_read_back() -> None:
    t = await asked_for_name()
    t.model.replies.append(UNCLEAR)
    await t.turn(YASH, text="Yash")

    assert t.state == "subject.new"
    assert t.session.pending == {"full_name_hi": "यश", "full_name_en": "Yash"}
    assert t.last()["kind"] == "readback"


async def test_a_reply_with_no_answer_on_the_second_reading_is_asked_again() -> None:
    t = await asked_for_name()
    t.model.replies.append(UNCLEAR)
    await t.turn(NO_ANSWER, text="hmm")

    assert t.session.pending == {}
    assert t.last()["kind"] == "clarify"
    assert t.last()["en"].endswith("What is your name?")


async def test_the_second_reading_is_told_the_question_and_what_it_should_learn() -> None:
    t = await asked_for_name()
    t.model.replies.append(UNCLEAR)
    await t.turn(YASH, text="Yash")

    system = t.model.calls[-1][0].content
    assert 'We asked: "What is your name?"' in system
    assert "name" in system.split("We are trying to learn:")[1].splitlines()[0]


async def test_the_second_reading_can_only_answer_or_say_there_is_no_answer() -> None:
    t = await asked_for_name()
    t.model.replies.append(UNCLEAR)
    await t.turn(NO_ANSWER, text="hmm")

    schema = json.dumps(t.model.schemas[-1])
    assert '"no_answer"' in schema and '"record_facts"' in schema
    assert '"say"' not in schema


async def test_a_second_reading_that_cannot_reach_the_model_keeps_the_first() -> None:
    t = await asked_for_name()
    await t.turn(UNCLEAR, text="hmm")

    assert t.state == "subject.new"
    assert t.last()["kind"] == "clarify"


async def test_a_plain_greeting_is_not_read_twice() -> None:
    t = await named()
    await t.turn(GREET, text="namaste")

    assert not t.of_type("answer.rechecked")


async def test_a_need_the_welcome_missed_is_found_on_the_second_reading() -> None:
    t = await named()
    t.model.replies.append(UNCLEAR)
    await t.turn(intent("apply", scheme_focus=["up_old_age_pension"]), text="pension chahiye")

    assert t.state == "intake.ask"


async def test_checking_someone_else_from_the_welcome_asks_who() -> None:
    t = await named()
    await t.turn(intent("switch_person"), text="meri maa ke liye dekhna hai")

    assert t.state == "subject.choose"


async def test_no_eligible_scheme_says_so_then_offers_to_check_someone_else() -> None:
    t = await not_eligible()
    assert "You do not qualify" in t.last()["en"]

    t.model.replies.append(OKAY)
    await t.turn(NO_ANSWER, text="theek hai")

    said = t.last()["en"]
    assert t.state == "welcome.greet"
    assert "someone else" in said
    assert said.endswith("What else can I help with?")


async def test_an_unclear_reply_after_no_scheme_asks_how_to_help_not_the_old_readback() -> None:
    t = await back_at_welcome()
    t.model.replies.append(UNCLEAR)
    await t.turn(NO_ANSWER, text="hmm")

    said = t.last()["en"]
    assert "I understood" not in said
    assert said.endswith("What else can I help with?")


async def test_facts_already_confirmed_are_not_read_back_again_at_the_welcome() -> None:
    t = await back_at_welcome()
    await t.turn(facts(age=30, gender="male"), text="main 30 saal ka aadmi hoon")

    assert t.state == "welcome.greet"
    assert "I understood" not in t.last()["en"]


async def test_after_help_finding_schemes_starts_the_questions_not_help_again() -> None:
    t = await named()
    await t.turn(intent("help"), text="aap kya karte ho")
    t.model.replies.append(intent("help"))

    await t.turn(intent("apply"), text="mujhe yojana dhoondhni hai")

    assert t.state == "intake.ask"
