"""Which facts intake asks for, built from the scheme data and the eligibility rules."""

from collections.abc import Iterable, Mapping, Sequence
from functools import cache

from sahayak.eligibility.engine import Status, catalog_key, evaluate, profile_from_facts
from sahayak.eligibility.schemes import SCHEMES, Scheme
from sahayak.schemes.sync import load_schemes

AREA = catalog_key("area")


@cache
def rule_schemes() -> dict[str, Scheme]:
    """Schemes in scope whose rules live in the eligibility engine, in schemes.json order."""
    engine = {s.id: s for s in SCHEMES}
    return {e.id: engine[e.id] for e in load_schemes() if e.rules_from == "engine"}


@cache
def scheme_ids() -> frozenset[str]:
    return frozenset(e.id for e in load_schemes())


def candidates(scheme_focus: Sequence[str]) -> list[Scheme]:
    schemes = rule_schemes()
    if not scheme_focus:
        return list(schemes.values())
    return [scheme for scheme_id, scheme in schemes.items() if scheme_id in scheme_focus]


def keys_of(scheme: Scheme) -> list[str]:
    keys: list[str] = []
    for condition in scheme.conditions:
        if condition.only_if_area is not None and AREA not in keys:
            keys.append(AREA)
        key = catalog_key(condition.field)
        if key not in keys:
            keys.append(key)
    return keys


def question_keys(schemes: Iterable[Scheme]) -> list[str]:
    """Each scheme's rule keys, taken in turn by position, without repeats."""
    columns = [keys_of(s) for s in schemes]
    out: list[str] = []
    for position in range(max((len(c) for c in columns), default=0)):
        for column in columns:
            if position < len(column) and column[position] not in out:
                out.append(column[position])
    return out


GROUPS: tuple[tuple[str, ...], ...] = (("age", "gender"),)


def next_questions(
    scheme_focus: Sequence[str],
    confirmed: Mapping[str, object],
    skip: Iterable[str] = (),
) -> list[str]:
    """The next key to ask, with the keys asked in the same question when they are missing too."""
    schemes = candidates(scheme_focus)
    results = evaluate(profile_from_facts(confirmed), schemes)
    missing = {
        catalog_key(m.field) for r in results if r.status != Status.not_eligible for m in r.missing
    }
    skipped = set(skip)
    open_keys = [k for k in question_keys(schemes) if k in missing and k not in skipped]
    if not open_keys:
        return []
    first = open_keys[0]
    group = next((g for g in GROUPS if first in g), (first,))
    return [first, *(k for k in group if k != first and k in open_keys)]


def next_question(
    scheme_focus: Sequence[str],
    confirmed: Mapping[str, object],
    skip: Iterable[str] = (),
) -> str | None:
    keys = next_questions(scheme_focus, confirmed, skip)
    return keys[0] if keys else None
