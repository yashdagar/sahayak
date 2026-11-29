"""#25's dialog behaviour, ported to the tool pipeline, plus the INTAKE and READBACK edge cases."""

from sahayak.agents.session import Stored
from tests.flow import NO, YES, Talk, facts, named

OPENING = facts(marital_status="widow", gender="female", other_pension=False)
KAMLA = (
    OPENING,
    YES,
    facts(age=64),
    YES,
    facts(area_type="rural"),
    YES,
    facts(annual_income=36_000),
    YES,
)
DONT_KNOW_INCOME = facts(unknown=("annual_income",))


async def talk(*replies: str) -> Talk:
    t = await named()
    await t.talk(*replies)
    return t


def results(t: Talk) -> dict[str, str]:
    result = t.of_type("eligibility.result")[-1]
    return {r["scheme_id"]: r["status"] for r in result.payload["results"]}


# ported from tests/test_dialog.py


async def test_kamla_qualifies_for_both_pensions_and_is_asked_to_choose() -> None:
    t = await talk(*KAMLA)

    assert t.state == "scheme.choose"
    assert results(t) == {"up_old_age_pension": "eligible", "up_widow_pension": "eligible"}
    assert "एक ही मिल सकती है" in t.last()["hi"]


async def test_state_survives_a_json_round_trip() -> None:
    t = await talk(OPENING)
    t.stored = Stored.model_validate(t.stored.model_dump(mode="json"))

    await t.turn(YES)

    assert t.session.confirmed["marital_status"] == "widow"


async def test_unconfirmed_facts_never_reach_the_eligibility_result() -> None:
    t = await talk(OPENING, YES, facts(age=64), YES, facts(area_type="rural"), YES)
    await t.turn(facts(annual_income=36_000))
    await t.turn(NO)
    await t.turn(DONT_KNOW_INCOME)

    assert "annual_income" not in t.session.confirmed
    assert results(t)["up_old_age_pension"] == "missing_proof"


# INTAKE.ASK edge cases


async def test_e_intake_01_every_fact_said_together_is_read_back_and_confirmed_at_once() -> None:
    t = await talk(
        facts(age=64, gender="female", marital_status="widow", area_type="rural"),
    )

    assert list(t.session.pending) == ["age", "gender", "marital_status", "area_type"]
    await t.turn(YES)
    assert t.session.pending == {}
    assert set(t.session.confirmed) >= {"age", "gender", "marital_status", "area_type"}


async def test_an_aadhaar_number_key_is_never_recorded() -> None:
    t = await named()
    t.model.replies.append(facts(aadhaar_number="x"))
    await t.turn(facts(age=64))

    assert t.of_type("tool.rejected")[-1].payload["reason"] == "not_in_catalog"
    assert "aadhaar_number" not in t.session.pending


# INTAKE.READBACK edge cases


async def test_a_yes_to_a_yes_no_question_is_not_read_back_again() -> None:
    t = await named()
    await t.talk(facts(age=64, gender="female", area_type="rural"), YES)
    assert t.last()["expects"] == "yes_no"

    await t.talk(facts(marital_status="widow"))

    assert t.session.confirmed["marital_status"] == "widow"
    assert t.state == "intake.ask"
    assert t.last()["kind"] != "readback"
