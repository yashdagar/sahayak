"""Kamla at the form: a made-up applicant, her answers, and the readbacks she says yes to."""

from typing import Any

from tests.flow import YES, Talk, facts
from tests.scheme_talk import at_plan

MOBILE_WORDS = "nau aath saat chhe paanch chaar teen do ek shunya"
MOBILE = "9876543210"
ACCOUNT = "31415926535"
IFSC = "SBIN0001234"
ADDRESS = facts(village="रामपुर", tehsil="फतेहपुर", district="बाराबंकी")


async def at_form() -> Talk:
    """Kamla has an income certificate: the old age pension form is open and asking."""
    t = await at_plan()
    await t.turn(YES)
    return t


async def typed(t: Talk, text: str) -> None:
    """A reply code reads itself: no model reply is scripted for it."""
    await t.turn(None, text=text)


async def fill_old_age(t: Talk, *, account: str = ACCOUNT) -> None:
    """Every field the old age pension still needs, each answer read back and confirmed."""
    await t.talk(facts(father_name_hi="रामलाल"), YES)
    await t.talk(ADDRESS, YES)
    await t.talk(facts(bank_name="State Bank of India"), YES)
    await typed(t, IFSC)
    await t.turn(YES)
    await typed(t, account)
    await t.turn(YES)
    await typed(t, MOBILE_WORDS)
    await t.turn(YES)


async def at_review() -> Talk:
    t = await at_form()
    await fill_old_age(t)
    return t


async def through_review(t: Talk) -> None:
    while t.state == "form.review":
        await t.turn(YES)


async def at_declare() -> Talk:
    t = await at_review()
    await through_review(t)
    return t


async def at_consent() -> Talk:
    t = await at_declare()
    await t.turn(YES)
    return t


def application(t: Talk) -> Any:
    return t.applications.states[-1]


def asked(t: Talk) -> str | None:
    return t.last().get("field")
