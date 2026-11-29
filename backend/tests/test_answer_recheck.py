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
    await t.talk(YES)
    return t


async def test_a_name_the_first_reading_missed_is_found_on_the_second_and_read_back() -> None:
    t = await asked_for_name()
    t.model.replies.append(UNCLEAR)
    await t.turn(YASH, text="Yash")

    assert t.state == "subject.new"
    assert t.session.pending == {"full_name_hi": "यश", "full_name_en": "Yash"}
    assert t.last()["kind"] == "readback"


async def test_no_eligible_scheme_says_so_then_offers_to_check_someone_else() -> None:
    t = await not_eligible()
    assert "You do not qualify" in t.last()["en"]

    t.model.replies.append(OKAY)
    await t.turn(NO_ANSWER, text="theek hai")

    said = t.last()["en"]
    assert t.state == "welcome.greet"
    assert "someone else" in said
    assert said.endswith("What else can I help with?")


async def test_after_help_finding_schemes_starts_the_questions_not_help_again() -> None:
    t = await named()
    await t.turn(intent("help"), text="aap kya karte ho")
    t.model.replies.append(intent("help"))

    await t.turn(intent("apply"), text="mujhe yojana dhoondhni hai")

    assert t.state == "intake.ask"
