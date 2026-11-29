import httpx
import pytest

from sahayak.eligibility.engine import Profile, SchemeResult, Status, evaluate

WIDOW_64 = Profile(
    age=64,
    gender="female",
    marital_status="widow",
    area="rural",
    annual_income=40_000,
    owns_cultivable_land=False,
    other_pension=False,
    income_tax_payer=False,
    government_employee=False,
)


def result(profile: Profile, scheme_id: str) -> SchemeResult:
    return next(r for r in evaluate(profile) if r.scheme_id == scheme_id)


def status(profile: Profile, scheme_id: str) -> Status:
    return result(profile, scheme_id).status


@pytest.mark.parametrize(("age", "expected"), [(17, Status.not_eligible), (18, Status.eligible)])
def test_widow_pension_age_boundary(age: int, expected: Status) -> None:
    assert status(WIDOW_64.model_copy(update={"age": age}), "up_widow_pension") == expected


@pytest.mark.parametrize(
    ("income", "expected"), [(200_000, Status.eligible), (200_001, Status.not_eligible)]
)
def test_widow_pension_income_boundary(income: int, expected: Status) -> None:
    profile = WIDOW_64.model_copy(update={"annual_income": income})

    assert status(profile, "up_widow_pension") == expected


def test_widow_pension_needs_the_husband_to_have_died() -> None:
    profile = WIDOW_64.model_copy(update={"marital_status": "married"})

    failed = result(profile, "up_widow_pension").failed

    assert [f.field for f in failed] == ["marital_status"]


@pytest.mark.parametrize(("age", "expected"), [(59, Status.not_eligible), (60, Status.eligible)])
def test_old_age_pension_age_boundary(age: int, expected: Status) -> None:
    assert status(WIDOW_64.model_copy(update={"age": age}), "up_old_age_pension") == expected


@pytest.mark.parametrize(
    ("area", "income", "expected"),
    [
        ("rural", 46_080, Status.eligible),
        ("rural", 46_081, Status.not_eligible),
        ("urban", 56_460, Status.eligible),
        ("urban", 56_461, Status.not_eligible),
    ],
)
def test_old_age_pension_income_limit_depends_on_area(
    area: str, income: int, expected: Status
) -> None:
    profile = WIDOW_64.model_copy(update={"area": area, "annual_income": income})

    assert status(profile, "up_old_age_pension") == expected


def test_another_pension_rules_out_both_state_pensions() -> None:
    profile = WIDOW_64.model_copy(update={"other_pension": True})

    assert status(profile, "up_widow_pension") == Status.not_eligible
    assert status(profile, "up_old_age_pension") == Status.not_eligible


def test_qualifying_for_both_state_pensions_asks_the_user_to_choose_one() -> None:
    widow = result(WIDOW_64, "up_widow_pension")
    old_age = result(WIDOW_64, "up_old_age_pension")

    assert widow.choose_one_of == ["up_old_age_pension"]
    assert old_age.choose_one_of == ["up_widow_pension"]


def test_an_unknown_fact_asks_for_the_document_that_settles_it() -> None:
    profile = WIDOW_64.model_copy(update={"annual_income": None})

    widow = result(profile, "up_widow_pension")

    assert widow.status == Status.missing_proof
    assert widow.missing[0].document_en == "income certificate from the tehsil"
    assert widow.missing[0].document_hi == "तहसील से आय प्रमाण पत्र"


def test_a_clear_failure_wins_over_missing_facts() -> None:
    profile = Profile(age=30, marital_status="married")

    assert status(profile, "up_old_age_pension") == Status.not_eligible


async def test_eligibility_endpoint_requires_sign_in(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/eligibility", json={"age": 64})

    assert response.status_code == 401
