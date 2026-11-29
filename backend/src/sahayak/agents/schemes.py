"""What the dialog says about a scheme, read from schemes.json: never written in code."""

from collections.abc import Iterable
from functools import cache
from urllib.parse import urlparse

from sahayak.agents.templates import Line
from sahayak.forms.definitions import FORMS
from sahayak.schemes.sync import SchemeEntry, load_schemes


@cache
def entries() -> dict[str, SchemeEntry]:
    return {e.id: e for e in load_schemes()}


def entry(scheme_id: str) -> SchemeEntry | None:
    return entries().get(scheme_id)


def scheme_name(scheme_id: str) -> Line:
    found = entry(scheme_id)
    if found is None:
        return scheme_id, scheme_id
    return found.name_hi.split(" (")[0], found.name_en


def short_name(scheme_id: str) -> Line:
    """The name without the bracketed detail, in both languages: for lines that name it twice."""
    hi, en = scheme_name(scheme_id)
    return hi, en.split(" (")[0]


def benefit(scheme_id: str) -> Line:
    found = entry(scheme_id)
    return (found.benefit_hi, found.benefit_en) if found else ("", "")


def office(scheme_id: str) -> Line:
    found = entry(scheme_id)
    if found is None or not found.office_hi or not found.office_en:
        return pair_of(found.issued_by_hi, found.issued_by_en) if found else ("", "")
    return found.office_hi, found.office_en


def pair_of(hi: str, en: str) -> Line:
    return hi.split(",")[0], en.split(",")[0]


def requires(scheme_id: str) -> list[str]:
    found = entry(scheme_id)
    return list(found.requires) if found else []


def exclusive_group(scheme_id: str) -> str | None:
    found = entry(scheme_id)
    return found.exclusive_group if found else None


def rules_from(scheme_id: str) -> str:
    found = entry(scheme_id)
    return found.rules_from if found else "engine"


def documents(scheme_id: str) -> list[tuple[str, Line]]:
    """The required documents a person brings (Sahayak's own declarations are left out)."""
    found = entry(scheme_id)
    if found is None:
        return []
    return [
        (d.key, (d.label_hi, d.label_en))
        for d in found.documents
        if d.required and not d.made_by_sahayak
    ]


def has_form(scheme_id: str) -> bool:
    return scheme_id in FORMS


def proven_by(fields: Iterable[str]) -> str | None:
    """A scheme Sahayak can apply for whose certificate settles every one of these facts."""
    wanted = set(fields)
    if not wanted:
        return None
    return next(
        (e.id for e in load_schemes() if e.proves and wanted <= set(e.proves) and has_form(e.id)),
        None,
    )


def nicknames(scheme_ids: Iterable[str]) -> dict[str, list[str]]:
    return {i: list(e.nicknames) for i in scheme_ids if (e := entry(i)) is not None}


def source_site(scheme_id: str) -> str:
    found = entry(scheme_id)
    if found is None:
        return ""
    host = urlparse(found.source_url).netloc
    return host.removeprefix("www.")
