import re

from tests.flow import YES, Talk, facts, intent, named
from tests.scripted import tool_call

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")
OLD_AGE, WIDOW = "up_old_age_pension", "up_widow_pension"
CERTIFICATE, RATION = "up_income_certificate", "up_ration_card"

WIDOW_64 = facts(marital_status="widow", gender="female", other_pension=False)
KAMLA = (
    WIDOW_64,
    YES,
    facts(age=64),
    YES,
    facts(area_type="rural"),
    YES,
    facts(annual_income=30_000),
    YES,
)
AAP_BATAO = tool_call("choose_scheme", ordinal=0)
INCOME_UNKNOWN = facts(unknown=("annual_income",))


def choose(**args: object) -> str:
    return tool_call("choose_scheme", **args)


def why(question: str = "kyun?") -> str:
    return tool_call("answer_about_scheme", scheme_id=OLD_AGE, question=question)


async def talk(*replies: str, focus: list[str] | None = None) -> Talk:
    t = await named()
    if focus is not None:
        await t.turn(intent("apply", scheme_focus=focus))
    await t.talk(*replies)
    return t


async def at_choice() -> Talk:
    return await talk(*KAMLA)


async def at_plan() -> Talk:
    t = await at_choice()
    await t.talk(AAP_BATAO, YES)
    return t


def spoken(t: Talk) -> str:
    return " ".join(p["hi"] for p in t.said(t.all_events))


def statuses(t: Talk) -> dict[str, str]:
    result = t.of_type("eligibility.result")[-1]
    return {r["scheme_id"]: r["status"] for r in result.payload["results"]}
