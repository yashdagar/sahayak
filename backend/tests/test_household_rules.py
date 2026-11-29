from sahayak.eligibility.engine import Profile, Status, evaluate_scheme
from sahayak.eligibility.household import Standing, evaluate_household
from sahayak.eligibility.schemes import widow_pension
from sahayak.forms.catalog.schema import Criterion

CRITERIA = [
    Criterion(key="owns_four_wheeler", effect="exclude_if_true"),
    Criterion(key="irrigated_land_acres", effect="exclude_if_above", threshold=5),
    Criterion(key="daily_wage_labourer", effect="include_if_true"),
]


def test_e_elig_08_widow_older_than_the_configured_cap_is_not_eligible() -> None:
    profile = Profile(
        age=70,
        gender="female",
        marital_status="widow",
        annual_income=50_000,
        other_pension=False,
    )
    assert evaluate_scheme(widow_pension(60), profile).status == Status.not_eligible
    assert evaluate_scheme(widow_pension(None), profile).status == Status.eligible


def test_household_with_an_exclusion_is_excluded_even_when_included() -> None:
    result = evaluate_household(
        CRITERIA,
        {"owns_four_wheeler": True, "irrigated_land_acres": 1, "daily_wage_labourer": True},
    )
    assert result.standing == Standing.excluded
    assert result.excluded_by == ["owns_four_wheeler"]


def test_household_over_the_land_limit_is_excluded() -> None:
    result = evaluate_household(
        CRITERIA,
        {"owns_four_wheeler": False, "irrigated_land_acres": 9, "daily_wage_labourer": False},
    )
    assert result.excluded_by == ["irrigated_land_acres"]


def test_household_with_an_inclusion_and_no_exclusion_is_included() -> None:
    result = evaluate_household(
        CRITERIA,
        {"owns_four_wheeler": False, "irrigated_land_acres": 1, "daily_wage_labourer": True},
    )
    assert result.standing == Standing.included


def test_household_with_every_answer_clear_may_apply() -> None:
    result = evaluate_household(
        CRITERIA,
        {"owns_four_wheeler": False, "irrigated_land_acres": 1, "daily_wage_labourer": False},
    )
    assert result.standing == Standing.may_apply


def test_household_with_unanswered_questions_is_undecided_and_lists_them() -> None:
    result = evaluate_household(CRITERIA, {"owns_four_wheeler": False})
    assert result.standing == Standing.undecided
    assert result.unanswered == ["irrigated_land_acres", "daily_wage_labourer"]


def test_a_limit_with_no_threshold_is_left_unanswered() -> None:
    result = evaluate_household(
        [Criterion(key="irrigated_land_acres", effect="exclude_if_above")],
        {"irrigated_land_acres": 20},
    )
    assert result.standing == Standing.undecided
