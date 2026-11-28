from collections.abc import Iterable, Mapping
from enum import StrEnum

from pydantic import BaseModel, Field

from sahayak.eligibility.schemes import PROOF_DOCUMENTS, SCHEMES, Area, Condition, Scheme


class MaritalStatus(StrEnum):
    married = "married"
    widow = "widow"
    widower = "widower"
    single = "single"
    separated = "separated"


class Gender(StrEnum):
    female = "female"
    male = "male"
    other = "other"


class Profile(BaseModel):
    age: int | None = Field(default=None, ge=0, le=125)
    gender: Gender | None = None
    marital_status: MaritalStatus | None = None
    area: Area | None = None
    annual_income: int | None = Field(default=None, ge=0, le=100_000_000)
    owns_cultivable_land: bool | None = None
    other_pension: bool | None = None
    income_tax_payer: bool | None = None
    government_employee: bool | None = None


CATALOG_KEYS: dict[str, str] = {"area": "area_type"}
ENGINE_KEYS: dict[str, str] = {catalog: engine for engine, catalog in CATALOG_KEYS.items()}


def catalog_key(field: str) -> str:
    return CATALOG_KEYS.get(field, field)


def profile_from_facts(facts: Mapping[str, object]) -> Profile:
    data = {ENGINE_KEYS.get(key, key): value for key, value in facts.items()}
    return Profile.model_validate({k: v for k, v in data.items() if k in Profile.model_fields})


class Status(StrEnum):
    eligible = "eligible"
    not_eligible = "not_eligible"
    missing_proof = "missing_proof"


class Reason(BaseModel):
    field: str
    hi: str
    en: str


class MissingFact(BaseModel):
    field: str
    document_hi: str
    document_en: str


class SchemeResult(BaseModel):
    scheme_id: str
    name_en: str
    name_hi: str
    status: Status
    failed: list[Reason]
    missing: list[MissingFact]
    source_url: str
    benefit_en: str
    benefit_hi: str
    choose_one_of: list[str] = Field(default_factory=list)


def _check(condition: Condition, value: object) -> bool:
    match condition.op:
        case "eq":
            return value == condition.value
        case "gte":
            return (
                isinstance(value, int)
                and isinstance(condition.value, int)
                and value >= condition.value
            )
        case "lte":
            return (
                isinstance(value, int)
                and isinstance(condition.value, int)
                and value <= condition.value
            )
        case "is_true":
            return value is True
        case "is_false":
            return value is False


def _applies(condition: Condition, profile: Profile) -> bool | None:
    if condition.only_if_area is None:
        return True
    if profile.area is None:
        return None
    return profile.area == condition.only_if_area


def evaluate_scheme(scheme: Scheme, profile: Profile) -> SchemeResult:
    failed: list[Reason] = []
    missing: dict[str, MissingFact] = {}

    def need(name: str) -> None:
        en, hi = PROOF_DOCUMENTS[name]
        missing.setdefault(name, MissingFact(field=name, document_hi=hi, document_en=en))

    for condition in scheme.conditions:
        applies = _applies(condition, profile)
        if applies is False:
            continue
        if applies is None:
            need("area")
            continue
        value = getattr(profile, condition.field)
        if value is None:
            need(condition.field)
        elif not _check(condition, value):
            failed.append(
                Reason(field=condition.field, hi=condition.reason_hi, en=condition.reason_en)
            )

    if failed:
        status = Status.not_eligible
    elif missing:
        status = Status.missing_proof
    else:
        status = Status.eligible

    return SchemeResult(
        scheme_id=scheme.id,
        name_en=scheme.name_en,
        name_hi=scheme.name_hi,
        status=status,
        failed=failed,
        missing=list(missing.values()),
        source_url=scheme.source_url,
        benefit_en=scheme.benefit_en,
        benefit_hi=scheme.benefit_hi,
    )


def evaluate(profile: Profile, schemes: Iterable[Scheme] = SCHEMES) -> list[SchemeResult]:
    schemes = tuple(schemes)
    results = [evaluate_scheme(s, profile) for s in schemes]
    groups: dict[str, list[SchemeResult]] = {}
    for scheme, result in zip(schemes, results, strict=True):
        if scheme.exclusive_group and result.status == Status.eligible:
            groups.setdefault(scheme.exclusive_group, []).append(result)
    for members in groups.values():
        if len(members) > 1:
            ids = [m.scheme_id for m in members]
            for member in members:
                member.choose_one_of = [i for i in ids if i != member.scheme_id]
    return results


def closest_scheme(results: list[SchemeResult]) -> SchemeResult | None:
    candidates = [r for r in results if r.status != Status.eligible]
    if not candidates or any(r.status == Status.eligible for r in results):
        return None
    return min(candidates, key=lambda r: (len(r.failed), len(r.missing)))
