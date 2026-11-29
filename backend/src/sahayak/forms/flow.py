import hashlib
import json
import secrets
from collections.abc import Callable, Mapping
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from sahayak.dialog.events import Event
from sahayak.forms.catalog.schema import load_catalog
from sahayak.forms.definitions import FORMS, FormSpec
from sahayak.forms.validation import FieldError, clean, mask

CodeMaker = Callable[[], str]


def random_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


class Status(StrEnum):
    collecting = "collecting"
    review = "review"
    submitted = "submitted"
    cancelled = "cancelled"


RETIRED_STATUSES = frozenset({"otp_sent", "locked"})
Source = str


class Declaration(BaseModel):
    text_hi: str
    text_en: str
    sha256: str
    at: datetime


class Consent(BaseModel):
    form_hash: str
    at: datetime
    speaker: str


class ApplicationState(BaseModel):
    scheme_id: str
    status: Status = Status.collecting
    values: dict[str, Any] = Field(default_factory=dict)
    reference: str | None = None
    declaration: Declaration | None = None
    consent: Consent | None = None

    @field_validator("status", mode="before")
    @classmethod
    def back_to_review(cls, value: object) -> object:
        return Status.review if value in RETIRED_STATUSES else value


class FlowError(Exception):
    def __init__(self, status: int, en: str, hi: str, field: str | None = None) -> None:
        super().__init__(en)
        self.status = status
        self.en = en
        self.hi = hi
        self.field = field


def spec_of(state: ApplicationState) -> FormSpec:
    return FORMS[state.scheme_id]


def missing(state: ApplicationState) -> list[str]:
    return [f.id for f in spec_of(state).required if f.id not in state.values]


def is_legacy(state: ApplicationState) -> bool:
    """Saved before the forms were read from the catalog: its values use other field ids."""
    if state.scheme_id not in FORMS:
        return True
    ids = {f.id for f in spec_of(state).fields}
    return any(key not in ids for key in state.values)


def form_hash(state: ApplicationState) -> str:
    raw = json.dumps({"scheme_id": state.scheme_id, "values": state.values}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def snapshot(state: ApplicationState) -> dict[str, Any]:
    spec = spec_of(state)
    return {
        "scheme_id": spec.scheme_id,
        "title_en": spec.title_en,
        "title_hi": spec.title_hi,
        "portal_url": spec.portal_url,
        "status": state.status,
        "reference": state.reference,
        "fields": [
            {
                "id": f.id,
                "label_en": f.label_en,
                "label_hi": f.label_hi,
                "section": f.section,
                "kind": f.kind,
                "choices": list(f.choices),
                "at_portal": f.at_portal,
                "required": f.required,
                "filled": f.id in state.values,
                "value": mask(f, state.values.get(f.id)),
            }
            for f in spec.fields
        ],
        "missing": missing(state),
    }


def _filled_events(
    state: ApplicationState, ids: list[str], source: Source | None = None
) -> list[Event]:
    spec = spec_of(state)
    events = []
    for field_id in ids:
        field = spec.field(field_id)
        if field is None:
            continue
        events.append(
            Event(
                type="form.field_filled",
                payload={
                    "field": field.id,
                    "label_en": field.label_en,
                    "label_hi": field.label_hi,
                    "value": mask(field, state.values[field.id]),
                    "index": [f.id for f in spec.fields].index(field.id),
                    **({"source": source} if source else {}),
                },
            )
        )
    return events


def _maybe_ready(state: ApplicationState) -> list[Event]:
    if state.status != Status.collecting or missing(state):
        return []
    state.status = Status.review
    return [Event(type="form.ready_for_consent", payload=snapshot(state))]


def prefill(facts: Mapping[str, Any], key: str) -> Any:
    if facts.get(key) is not None:
        return facts[key]
    spec = load_catalog().fields.get(key)
    if spec is not None and spec.same_as and facts.get(spec.same_as) is not None:
        return facts[spec.same_as]
    return None


def open_application(
    scheme_id: str, facts: Mapping[str, Any]
) -> tuple[ApplicationState, list[Event]]:
    """A new application, filled from facts already confirmed (catalog keys)."""
    if scheme_id not in FORMS:
        raise FlowError(404, "There is no form for this scheme yet.", "इस योजना का फ़ॉर्म अभी नहीं है।")
    state = ApplicationState(scheme_id=scheme_id)
    spec = spec_of(state)
    for field in spec.to_fill:
        value = prefill(facts, field.id)
        if isinstance(value, str):
            value = value.strip() or None
        if value is not None:
            state.values[field.id] = value
    prefilled = [f.id for f in spec.to_fill if f.id in state.values]
    events = [Event(type="form.opened", payload=snapshot(state))]
    events += _filled_events(state, prefilled, "profile")
    events += _maybe_ready(state)
    return state, events


def _require(state: ApplicationState, *allowed: Status) -> None:
    if state.status not in allowed:
        raise FlowError(
            409,
            f"The application is {state.status.value} and cannot do that now.",
            "आवेदन अभी इस चरण में नहीं है।",
        )


def set_values(
    state: ApplicationState,
    values: Mapping[str, object],
    today: date,
    source: Source | None = None,
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.collecting, Status.review)
    spec = spec_of(state)
    next_state = state.model_copy(deep=True)
    changed: list[str] = []
    for field_id, raw in values.items():
        field = spec.field(field_id)
        if field is None or field.at_portal:
            raise FlowError(
                422, f"{field_id} is not a field on this form.", "यह फ़ॉर्म का हिस्सा नहीं है।", field_id
            )
        try:
            value = clean(field, raw, today)
        except FieldError as e:
            raise FlowError(422, e.en, e.hi, e.field) from e
        if next_state.values.get(field_id) != value:
            next_state.values[field_id] = value
            changed.append(field_id)
    if changed:
        next_state.declaration, next_state.consent = None, None
    if next_state.status == Status.review and changed:
        next_state.status = Status.collecting
    events = _filled_events(next_state, changed, source)
    events += _maybe_ready(next_state)
    return next_state, events


def declare(
    state: ApplicationState, text_hi: str, text_en: str, now: datetime
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.review)
    next_state = state.model_copy(deep=True)
    digest = hashlib.sha256(f"{text_hi}\n{text_en}".encode()).hexdigest()
    next_state.declaration = Declaration(text_hi=text_hi, text_en=text_en, sha256=digest, at=now)
    return next_state, [
        Event(type="form.declared", payload={"sha256": digest, "at": now.isoformat()})
    ]


def consent(
    state: ApplicationState,
    agree: bool,
    now: datetime,
    make_reference: CodeMaker = random_code,
    speaker: str = "self",
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.review)
    next_state = state.model_copy(deep=True)
    if not agree:
        return next_state, [Event(type="form.consent_declined", payload=snapshot(next_state))]
    digest = form_hash(next_state)
    next_state.consent = Consent(form_hash=digest, at=now, speaker=speaker)
    next_state.status = Status.submitted
    next_state.reference = f"SHY-{now:%y%m%d}-{make_reference()}"
    return next_state, [
        Event(
            type="form.consented",
            payload={"at": now.isoformat(), "form_hash": digest, "speaker": speaker},
        ),
        Event(
            type="form.submitted",
            payload={"reference": next_state.reference, "simulated": True, **snapshot(next_state)},
        ),
    ]


def cancel(state: ApplicationState) -> tuple[ApplicationState, list[Event]]:
    if state.status in {Status.submitted, Status.cancelled}:
        raise FlowError(409, "This application is already closed.", "यह आवेदन पहले ही बंद है।")
    next_state = state.model_copy(deep=True)
    next_state.status = Status.cancelled
    return next_state, [Event(type="form.cancelled", payload={})]
