from typing import Any, Literal

from pydantic import BaseModel, Field

from sahayak.eligibility.engine import ENGINE_KEYS

STATE_VERSION = 2
CLOSED_STATES = frozenset({"done", "cancelled"})


class Person(BaseModel):
    person_id: str | None = None
    name_hi: str | None = None
    name_en: str | None = None
    relation: str = "self"
    is_self: bool = True
    used: bool = False

    @property
    def shown(self) -> str:
        return self.name_hi or self.name_en or ""


class Spoken(BaseModel):
    kind: str = "question"
    hi: str = ""
    en: str = ""
    expects: str = "open"
    field: str | None = None


class Task(BaseModel):
    scheme_id: str
    status: Literal["active", "waiting", "queued", "parked", "done"]
    waiting_for: str | None = None


class Consent(BaseModel):
    form_hash: str
    at: str
    speaker: Literal["self", "relative"] = "self"


class Saved(BaseModel):
    confirmed: dict[str, Any] = Field(default_factory=dict)
    unknown: list[str] = Field(default_factory=list)
    committed: list[str] = Field(default_factory=list)
    scheme_focus: list[str] = Field(default_factory=list)
    tasks: list[Task] = Field(default_factory=list)


class Session(BaseModel):
    subject: Person | None = None
    candidate: Person | None = None
    options: list[Person] = Field(default_factory=list)
    open_work: list[str] = Field(default_factory=list)
    confirmed: dict[str, Any] = Field(default_factory=dict)
    pending: dict[str, Any] = Field(default_factory=dict)
    queued: dict[str, Any] = Field(default_factory=dict)
    approx: list[str] = Field(default_factory=list)
    unknown: list[str] = Field(default_factory=list)
    committed: list[str] = Field(default_factory=list)
    scheme_focus: list[str] = Field(default_factory=list)
    saved: dict[str, Saved] = Field(default_factory=dict)
    scheme_options: list[str] = Field(default_factory=list)
    scheme_candidate: str | None = None
    chosen_scheme: str | None = None
    plan_step: Literal["have", "plan", "certificate"] | None = None
    tasks: list[Task] = Field(default_factory=list)
    asking: str | None = None
    asking_also: list[str] = Field(default_factory=list)
    renaming: bool = False
    which_wrong: bool = False
    offer: str | None = None
    misses: int = 0
    name_tries: int = 0
    return_to: str | None = None
    queued_question: str | None = None
    captcha: dict[str, Any] | None = None
    docs_for: str | None = None
    docs_left: list[str] = Field(default_factory=list)
    docs_skipped: list[str] = Field(default_factory=list)
    doc_facts: dict[str, Any] = Field(default_factory=dict)
    doc_mismatch: dict[str, Any] | None = None
    captcha_tries: int = 0
    lang: Literal["hi", "en"] | None = None
    consent: Consent | None = None
    last: Spoken = Field(default_factory=Spoken)
    form_field: str | None = None
    form_open: list[str] = Field(default_factory=list)
    form_filled: list[str] = Field(default_factory=list)
    reference: str | None = None
    form_pending: dict[str, Any] = Field(default_factory=dict)
    form_queued: dict[str, Any] = Field(default_factory=dict)
    form_back: bool = False
    form_tries: int = 0
    account_check: bool = False
    account_ok: bool = False
    review_group: int | None = None
    review_which: list[str] = Field(default_factory=list)
    declare_item: int | None = None

    def clear_form(self) -> None:
        self.form_field, self.form_pending, self.form_queued = None, {}, {}
        self.form_open, self.form_filled = [], []
        self.form_back, self.form_tries = False, 0
        self.account_check, self.account_ok = False, False
        self.review_group, self.review_which, self.declare_item = None, [], None

    @property
    def other(self) -> bool:
        person = self.subject or self.candidate
        return person is not None and not person.is_self

    @property
    def active_task(self) -> Task | None:
        return next((t for t in self.tasks if t.status == "active"), None)

    @property
    def female(self) -> bool:
        return (self.pending.get("gender") or self.confirmed.get("gender")) == "female"

    def stash(self) -> None:
        if self.subject is None or self.subject.person_id is None:
            return
        self.saved[self.subject.person_id] = Saved(
            confirmed=self.confirmed,
            unknown=self.unknown,
            committed=self.committed,
            scheme_focus=self.scheme_focus,
            tasks=self.tasks,
        )
        self.confirmed, self.unknown, self.committed, self.scheme_focus = {}, [], [], []
        self.pending, self.queued, self.approx = {}, {}, []
        self.asking, self.which_wrong, self.offer = None, False, None
        self.tasks, self.scheme_options = [], []
        self.scheme_candidate, self.chosen_scheme, self.plan_step = None, None, None
        self.asking_also = []
        self.clear_form()

    def restore(self, person_id: str) -> bool:
        saved = self.saved.pop(person_id, None)
        if saved is None:
            return False
        self.confirmed, self.unknown = saved.confirmed, saved.unknown
        self.committed, self.scheme_focus = saved.committed, saved.scheme_focus
        self.tasks = saved.tasks
        return bool(self.confirmed)


class Stored(BaseModel):
    v: int = STATE_VERSION
    state: str
    session: Session = Field(default_factory=Session)
    memory: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def load(cls, raw: dict[str, Any]) -> "Stored":
        if raw.get("v") != STATE_VERSION:
            return cls(state="done")
        return cls.model_validate(raw)

    @property
    def closed(self) -> bool:
        return self.state in CLOSED_STATES

    @property
    def phase(self) -> str:
        if self.state in CLOSED_STATES or self.state == "paused":
            return self.state
        if self.state in ("intake.readback", "form.readback") or (
            self.state == "subject.new" and self.session.pending
        ):
            return "readback"
        return "asking"


def app_key(key: str) -> str:
    return ENGINE_KEYS.get(key, key)


def app_facts(facts: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if "full_name_hi" in facts or "full_name_en" in facts:
        out["name"] = {"hi": facts.get("full_name_hi"), "en": facts.get("full_name_en")}
    for key, value in facts.items():
        if not key.startswith("full_name_"):
            out[app_key(key)] = value
    return out


def app_profile(session: Session) -> dict[str, Any]:
    out: dict[str, Any] = {}
    person = session.subject
    if person is not None and person.name_hi and person.name_en:
        out["name"] = {"hi": person.name_hi, "en": person.name_en}
    return out | app_facts(session.confirmed)
