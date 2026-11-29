import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from pydantic import ValidationError

from sahayak.eligibility.engine import ENGINE_KEYS, Profile
from sahayak.forms.catalog.schema import FieldDef, FieldType, Storage, load_catalog

RESERVED = frozenset({"scheme_focus"})
NAME_KEYS = ("full_name_hi", "full_name_en")
MAX_TEXT = 120
YEAR = re.compile(r"^(19|20)\d{2}$")


@dataclass
class Checked:
    facts: dict[str, Any] = field(default_factory=dict)
    dropped: list[str] = field(default_factory=list)
    approx: list[str] = field(default_factory=list)


def _bases(token: str) -> int:
    """Devanagari consonants and independent vowels: one per akshara, ignoring vowel signs."""
    return sum(1 for ch in token if "\u0904" <= ch <= "\u0939" or "\u0958" <= ch <= "\u0961")


def _is_letter(token: str) -> bool:
    if _bases(token) == 1 and all("\u0900" <= ch <= "\u097f" for ch in token):
        return "\u094d" not in token
    return len(token) == 1 and token.isascii() and token.isalpha()


def join_spelled(name: str) -> str:
    """'क म ला देवी' -> 'कमला देवी', 'K A M L A Devi' -> 'Kamla Devi'. Initials ('R K') stay."""
    words: list[str] = []
    run: list[str] = []

    def flush() -> None:
        latin = all(t.isascii() for t in run)
        if len(run) >= (3 if latin else 2):
            joined = "".join(run)
            words.append(joined.capitalize() if latin else joined)
        else:
            words.extend(run)
        run.clear()

    for token in name.replace(",", " ").split():
        if _is_letter(token):
            run.append(token)
        else:
            flush()
            words.append(token)
    flush()
    return " ".join(words)


def catalog_field(key: str) -> FieldDef | None:
    return load_catalog().fields.get(key)


def key_problems(keys: list[str], *, reserved: frozenset[str] = frozenset()) -> list[str]:
    problems = []
    for key in keys:
        if key in reserved:
            continue
        spec = catalog_field(key)
        if spec is None:
            problems.append(f"facts.{key}: not a field in the catalog. Use only the keys listed.")
        elif spec.storage == Storage.never_stored:
            problems.append(f"facts.{key}: this is never spoken or recorded.")
    return problems


def _number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return value
    if isinstance(value, str) and re.fullmatch(r"\d+(\.\d+)?", value.strip()):
        return float(value)
    return None


def _value(spec: FieldDef, value: object) -> object | None:
    match spec.type:
        case FieldType.number:
            number = _number(value)
            if number is None:
                return None
            if spec.min is not None and number < spec.min:
                return None
            if spec.max is not None and number > spec.max:
                return None
            return int(number) if float(number).is_integer() else number
        case FieldType.boolean:
            return value if isinstance(value, bool) else None
        case FieldType.choice:
            allowed = {c.value for c in spec.choices}
            return value if isinstance(value, str) and value in allowed else None
        case FieldType.date:
            try:
                day = date.fromisoformat(str(value).strip())
            except ValueError:
                return None
            return day.isoformat() if day <= date.today() else None
        case FieldType.phone | FieldType.account | FieldType.ifsc | FieldType.id_number:
            return None
        case _:
            if not isinstance(value, str) or not value.strip():
                return None
            text = value.strip()[:MAX_TEXT]
            if spec.key in NAME_KEYS:
                if any(ch.isdigit() for ch in text):
                    return None
                text = join_spelled(text)
            return text


def _engine_ok(key: str, value: object) -> bool:
    engine_key = ENGINE_KEYS.get(key, key)
    if engine_key not in Profile.model_fields:
        return True
    try:
        Profile.model_validate({engine_key: value})
    except ValidationError:
        return False
    return True


def check_facts(raw: dict[str, Any], *, today: date | None = None) -> Checked:
    """Keep the values the catalog allows. Keys must already have passed `key_problems`."""
    checked = Checked()
    for key, value in raw.items():
        if key in RESERVED:
            continue
        spec = catalog_field(key)
        if spec is None:
            checked.dropped.append(key)
            continue
        if key == "date_of_birth" and isinstance(value, str | int) and YEAR.match(str(value)):
            year = (today or date.today()).year
            age = _value(load_catalog().fields["age"], year - int(value))
            if age is None:
                checked.dropped.append(key)
            else:
                checked.facts["age"] = age
                checked.approx.append("age")
            continue
        clean = _value(spec, value)
        if clean is None or not _engine_ok(key, clean):
            checked.dropped.append(key)
            continue
        checked.facts[key] = clean
    return checked


def spoken_facts(facts: dict[str, Any]) -> dict[str, Any]:
    """The facts a model may see: never a number kept encrypted (mobile, bank account)."""
    out = {}
    for key, value in facts.items():
        spec = catalog_field(key)
        if spec is None or spec.storage == Storage.stored:
            out[key] = value
    return out


def known_unknowns(keys: list[str]) -> list[str]:
    return [k for k in keys if k in load_catalog().fields]


def proof_of(key: str) -> tuple[str, str] | None:
    from sahayak.eligibility.schemes import PROOF_DOCUMENTS

    spec = catalog_field(key)
    if spec is not None and spec.proof_hi and spec.proof_en:
        return spec.proof_hi, spec.proof_en
    engine = ENGINE_KEYS.get(key, key)
    if engine in PROOF_DOCUMENTS:
        en, hi = PROOF_DOCUMENTS[engine]
        return hi, en
    return None
