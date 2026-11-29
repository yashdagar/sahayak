"""WELCOME.GREET edge cases."""

from sahayak.agents.session import Person
from sahayak.people.directory import OpenWork
from tests.flow import Talk, facts, named

ME = Person(person_id="me", name_hi="कमला देवी", name_en="Kamla Devi", used=True)


async def test_e_welcome_01_life_facts_go_straight_to_a_readback() -> None:
    t = await named()
    await t.turn(facts(marital_status="widow", other_pension=False))

    assert t.state == "intake.readback"
    assert t.session.pending == {"marital_status": "widow", "other_pension": False}


async def test_e_welcome_06_a_returning_user_hears_the_status_first() -> None:
    work = OpenWork(person=ME, scheme_id="up_widow_pension", status="review")
    t = Talk(people=[ME], work=work)
    await t.start()

    assert t.state == "welcome.greet"
    assert "विधवा पेंशन का फ़ॉर्म जाँच पर है" in t.last()["hi"]
    assert t.last()["expects"] == "open"
