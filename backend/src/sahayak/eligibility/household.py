from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel, Field

from sahayak.forms.catalog.schema import Criterion


class Standing(StrEnum):
    excluded = "excluded"
    included = "included"
    may_apply = "may_apply"
    undecided = "undecided"


class HouseholdResult(BaseModel):
    standing: Standing
    excluded_by: list[str] = Field(default_factory=list)
    included_by: list[str] = Field(default_factory=list)
    unanswered: list[str] = Field(default_factory=list)


def _holds(criterion: Criterion, value: object) -> bool | None:
    if value is None:
        return None
    if criterion.effect == "exclude_if_above":
        if criterion.threshold is None or isinstance(value, bool):
            return None
        return isinstance(value, int | float) and value > criterion.threshold
    return value is True


def evaluate_household(criteria: list[Criterion], answers: Mapping[str, object]) -> HouseholdResult:
    excluded_by: list[str] = []
    included_by: list[str] = []
    unanswered: list[str] = []
    for criterion in criteria:
        held = _holds(criterion, answers.get(criterion.key))
        if held is None:
            unanswered.append(criterion.key)
        elif held and criterion.effect == "include_if_true":
            included_by.append(criterion.key)
        elif held:
            excluded_by.append(criterion.key)
    if excluded_by:
        standing = Standing.excluded
    elif included_by:
        standing = Standing.included
    elif unanswered:
        standing = Standing.undecided
    else:
        standing = Standing.may_apply
    return HouseholdResult(
        standing=standing,
        excluded_by=excluded_by,
        included_by=included_by,
        unanswered=unanswered,
    )
