import httpx
import pytest

from sahayak.eligibility.engine import Profile, SchemeResult, Status, closest_scheme, evaluate
from tests.conftest import signup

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


def test_pm_kisan_needs_land_in_the_users_name() -> None:
    assert status(WIDOW_64, "pm_kisan") == Status.not_eligible
    owner = WIDOW_64.model_copy(update={"owns_cultivable_land": True})
    assert status(owner, "pm_kisan") == Status.eligible


@pytest.mark.parametrize("exclusion", ["income_tax_payer", "government_employee"])
def test_pm_kisan_exclusions(exclusion: str) -> None:
    profile = WIDOW_64.model_copy(update={"owns_cultivable_land": True, exclusion: True})

    assert status(profile, "pm_kisan") == Status.not_eligible


def test_an_unknown_fact_asks_for_the_document_that_settles_it() -> None:
    profile = WIDOW_64.model_copy(update={"annual_income": None})

    widow = result(profile, "up_widow_pension")

    assert widow.status == Status.missing_proof
    assert widow.missing[0].document_en == "income certificate from the tehsil"
    assert widow.missing[0].document_hi == "तहसील से आय प्रमाण पत्र"


def test_unknown_area_asks_for_address_proof_for_the_old_age_income_limit() -> None:
    profile = WIDOW_64.model_copy(update={"area": None})

    old_age = result(profile, "up_old_age_pension")

    assert old_age.status == Status.missing_proof
    assert [m.field for m in old_age.missing] == ["area"]


def test_a_clear_failure_wins_over_missing_facts() -> None:
    profile = Profile(age=30, marital_status="married")

    assert status(profile, "up_old_age_pension") == Status.not_eligible


def test_an_empty_profile_needs_proof_for_everything_and_is_never_eligible() -> None:
    results = evaluate(Profile())

    assert all(r.status == Status.missing_proof for r in results)


def test_every_result_carries_reasons_in_hindi_and_a_source_link() -> None:
    profile = Profile(
        age=30,
        marital_status="married",
        area="rural",
        annual_income=500_000,
        owns_cultivable_land=False,
    )

    for r in evaluate(profile):
        assert r.source_url.startswith("https://www.myscheme.gov.in/")
        assert all(f.hi and f.en for f in r.failed)


def test_married_woman_of_45_is_not_eligible_and_gets_the_closest_scheme() -> None:
    profile = Profile(
        age=45,
        gender="female",
        marital_status="married",
        area="rural",
        annual_income=60_000,
        owns_cultivable_land=False,
        other_pension=False,
        income_tax_payer=False,
        government_employee=False,
    )

    results = evaluate(profile)
    closest = closest_scheme(results)

    assert all(r.status == Status.not_eligible for r in results)
    assert closest is not None


def test_farmer_of_52_is_eligible_only_for_pm_kisan() -> None:
    farmer = Profile(
        age=52,
        gender="male",
        marital_status="married",
        area="rural",
        annual_income=90_000,
        owns_cultivable_land=True,
        other_pension=False,
        income_tax_payer=False,
        government_employee=False,
    )

    eligible = [r.scheme_id for r in evaluate(farmer) if r.status == Status.eligible]

    assert eligible == ["pm_kisan"]


def test_there_is_no_closest_scheme_when_something_already_fits() -> None:
    assert closest_scheme(evaluate(WIDOW_64)) is None


async def test_eligibility_endpoint_requires_sign_in(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/eligibility", json={"age": 64})

    assert response.status_code == 401


async def test_eligibility_endpoint_returns_results_for_the_profile(
    client: httpx.AsyncClient,
) -> None:
    token = (await signup(client)).json()["access_token"]

    response = await client.post(
        "/api/eligibility",
        json=WIDOW_64.model_dump(mode="json"),
        headers={"Authorization": f"Bearer {token}"},
    )

    body = response.json()
    assert response.status_code == 200
    assert {r["scheme_id"]: r["status"] for r in body["results"]} == {
        "up_widow_pension": "eligible",
        "up_old_age_pension": "eligible",
        "pm_kisan": "not_eligible",
    }
    assert body["closest_scheme_id"] is None


async def test_eligibility_endpoint_rejects_impossible_values(client: httpx.AsyncClient) -> None:
    token = (await signup(client)).json()["access_token"]

    response = await client.post(
        "/api/eligibility",
        json={"age": -3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
