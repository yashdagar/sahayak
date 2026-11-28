import hashlib
import hmac
import secrets
from collections.abc import Callable, Mapping
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from sahayak.dialog.engine import Event
from sahayak.forms.definitions import FORMS, FormSpec
from sahayak.forms.validation import FieldError, clean, mask

OTP_TTL = timedelta(minutes=5)
OTP_RESEND_AFTER = timedelta(seconds=30)
OTP_MAX_ATTEMPTS = 3
OTP_MAX_SENDS = 3

CodeMaker = Callable[[], str]


def random_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


class Status(StrEnum):
    collecting = "collecting"
    review = "review"
    otp_sent = "otp_sent"
    locked = "locked"
    submitted = "submitted"
    cancelled = "cancelled"


class Otp(BaseModel):
    code_hash: str
    expires_at: datetime
    sent_at: datetime
    attempts_left: int = OTP_MAX_ATTEMPTS
    sends: int = 1


class ApplicationState(BaseModel):
    scheme_id: str
    status: Status = Status.collecting
    values: dict[str, Any] = Field(default_factory=dict)
    otp: Otp | None = None
    reference: str | None = None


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
    return [f.id for f in spec_of(state).to_fill if f.id not in state.values]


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
                "filled": f.id in state.values,
                "value": mask(f, state.values.get(f.id)),
            }
            for f in spec.fields
        ],
        "missing": missing(state),
    }


def _filled_events(state: ApplicationState, ids: list[str]) -> list[Event]:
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
                },
            )
        )
    return events


def _maybe_ready(state: ApplicationState) -> list[Event]:
    if state.status != Status.collecting or missing(state):
        return []
    state.status = Status.review
    return [Event(type="form.ready_for_consent", payload=snapshot(state))]


def open_application(
    scheme_id: str, profile: Mapping[str, Any], applicant_name: str
) -> tuple[ApplicationState, list[Event]]:
    if scheme_id not in FORMS:
        raise FlowError(404, "There is no form for this scheme yet.", "इस योजना का फ़ॉर्म अभी नहीं है।")
    state = ApplicationState(scheme_id=scheme_id)
    spec = spec_of(state)
    for field in spec.to_fill:
        if field.id == "applicant_name" and applicant_name.strip():
            state.values[field.id] = applicant_name.strip()
        elif field.from_profile and profile.get(field.from_profile) is not None:
            state.values[field.id] = profile[field.from_profile]
    prefilled = [f.id for f in spec.to_fill if f.id in state.values]
    events = [Event(type="form.opened", payload=snapshot(state))]
    events += _filled_events(state, prefilled)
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
    state: ApplicationState, values: Mapping[str, object], today: date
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
    if next_state.status == Status.review and changed:
        next_state.status = Status.collecting
    events = _filled_events(next_state, changed)
    events += _maybe_ready(next_state)
    return next_state, events


def _send_otp(state: ApplicationState, now: datetime, make_code: CodeMaker) -> list[Event]:
    code = make_code()
    sends = state.otp.sends + 1 if state.otp else 1
    state.otp = Otp(code_hash=_hash(code), expires_at=now + OTP_TTL, sent_at=now, sends=sends)
    state.status = Status.otp_sent
    mobile = str(state.values.get("mobile", ""))
    return [
        Event(
            type="otp.requested",
            payload={
                "to": "X" * max(0, len(mobile) - 4) + mobile[-4:],
                "expires_in": int(OTP_TTL.total_seconds()),
                "resend_after": int(OTP_RESEND_AFTER.total_seconds()),
                "sends_left": OTP_MAX_SENDS - sends,
                "_code": code,
            },
        )
    ]


def consent(
    state: ApplicationState, agree: bool, now: datetime, make_code: CodeMaker = random_code
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.review, Status.locked)
    next_state = state.model_copy(deep=True)
    next_state.otp = None
    if not agree:
        next_state.status = Status.review
        return next_state, [Event(type="form.consent_declined", payload=snapshot(next_state))]
    events = [Event(type="form.consented", payload={"at": now.isoformat()})]
    events += _send_otp(next_state, now, make_code)
    return next_state, events


def resend_otp(
    state: ApplicationState, now: datetime, make_code: CodeMaker = random_code
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.otp_sent)
    assert state.otp is not None
    wait = state.otp.sent_at + OTP_RESEND_AFTER - now
    if wait.total_seconds() > 0:
        seconds = int(wait.total_seconds()) + 1
        raise FlowError(
            429, f"Wait {seconds} seconds before asking again.", f"{seconds} सेकंड बाद फिर माँगिए।"
        )
    if state.otp.sends >= OTP_MAX_SENDS:
        raise FlowError(
            429,
            "The code was sent too many times. Try again later.",
            "कोड बहुत बार भेजा जा चुका है। बाद में कोशिश कीजिए।",
        )
    next_state = state.model_copy(deep=True)
    return next_state, _send_otp(next_state, now, make_code)


def verify_otp(
    state: ApplicationState, code: str, now: datetime, make_reference: CodeMaker = random_code
) -> tuple[ApplicationState, list[Event]]:
    _require(state, Status.otp_sent)
    next_state = state.model_copy(deep=True)
    otp = next_state.otp
    assert otp is not None
    if now >= otp.expires_at:
        return next_state, [Event(type="otp.expired", payload={})]
    if hmac.compare_digest(otp.code_hash, _hash(code.strip())):
        next_state.status = Status.submitted
        next_state.otp = None
        next_state.reference = f"SHY-{now:%y%m%d}-{make_reference()}"
        return next_state, [
            Event(type="otp.verified", payload={}),
            Event(
                type="form.submitted",
                payload={
                    "reference": next_state.reference,
                    "simulated": True,
                    **snapshot(next_state),
                },
            ),
        ]
    otp.attempts_left -= 1
    if otp.attempts_left <= 0:
        next_state.status = Status.locked
        next_state.otp = None
        return next_state, [Event(type="otp.locked", payload={})]
    return next_state, [Event(type="otp.wrong", payload={"attempts_left": otp.attempts_left})]


def cancel(state: ApplicationState) -> tuple[ApplicationState, list[Event]]:
    if state.status in {Status.submitted, Status.cancelled}:
        raise FlowError(409, "This application is already closed.", "यह आवेदन पहले ही बंद है।")
    next_state = state.model_copy(deep=True)
    next_state.status = Status.cancelled
    next_state.otp = None
    return next_state, [Event(type="form.cancelled", payload={})]
