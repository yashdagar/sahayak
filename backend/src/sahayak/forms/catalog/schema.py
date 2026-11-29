import json
from enum import StrEnum
from functools import cache
from pathlib import Path

from pydantic import BaseModel, Field, model_validator

HERE = Path(__file__).parent


class FieldType(StrEnum):
    text = "text"
    number = "number"
    date = "date"
    choice = "choice"
    boolean = "boolean"
    phone = "phone"
    email = "email"
    ifsc = "ifsc"
    account = "account"
    id_number = "id_number"


class Owner(StrEnum):
    person = "person"
    household = "household"


class Storage(StrEnum):
    stored = "stored"
    encrypted = "encrypted"
    never_stored = "never_stored"


class Subject(StrEnum):
    applicant = "applicant"
    head = "head"
    household = "household"
    member = "member"


class Choice(BaseModel):
    value: str
    label_hi: str
    label_en: str


class FieldDef(BaseModel):
    key: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    label_hi: str
    label_en: str
    type: FieldType
    owner: Owner
    storage: Storage = Storage.stored
    choices: list[Choice] = Field(default_factory=list)
    proof_hi: str | None = None
    proof_en: str | None = None
    min: float | None = None
    max: float | None = None
    same_as: str | None = None

    @model_validator(mode="after")
    def choices_match_type(self) -> "FieldDef":
        if (self.type == FieldType.choice) != bool(self.choices):
            raise ValueError(f"{self.key}: choices are required for, and only for, choice fields")
        return self


class FormField(BaseModel):
    key: str
    subject: Subject
    required: bool = False
    note_en: str | None = None


class Section(BaseModel):
    id: str
    title_hi: str
    title_en: str
    fields: list[FormField]


class RepeatingGroup(BaseModel):
    id: str
    title_hi: str
    title_en: str
    subject: Subject = Subject.member
    max_rows: int | None = None
    columns: list[FormField]


class Criterion(BaseModel):
    key: str
    effect: str = Field(pattern=r"^(exclude_if_true|include_if_true|exclude_if_above)$")
    threshold: float | None = None


class Document(BaseModel):
    id: str
    label_hi: str
    label_en: str
    required: bool = True


class Source(BaseModel):
    url: str
    read_on: str
    method: str
    verified: bool


class FormDefinition(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    version: int = Field(ge=1)
    scheme_id: str
    state: str | None = None
    title_hi: str
    title_en: str
    portal_url: str
    applies_to: Owner
    head_rule_hi: str | None = None
    head_rule_en: str | None = None
    sections: list[Section]
    repeating: list[RepeatingGroup] = Field(default_factory=list)
    eligibility: list[Criterion] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    source: Source

    def field_keys(self) -> list[str]:
        keys = [f.key for s in self.sections for f in s.fields]
        keys += [c.key for g in self.repeating for c in g.columns]
        keys += [c.key for c in self.eligibility]
        return keys


class Catalog(BaseModel):
    fields: dict[str, FieldDef]
    forms: dict[str, FormDefinition]

    @model_validator(mode="after")
    def references_resolve(self) -> "Catalog":
        for form in self.forms.values():
            missing = [k for k in form.field_keys() if k not in self.fields]
            if missing:
                raise ValueError(f"{form.id} uses unknown fields: {missing}")
        for spec in self.fields.values():
            if spec.same_as and spec.same_as not in self.fields:
                raise ValueError(f"{spec.key}: same_as {spec.same_as} is not a field")
        return self


@cache
def load_catalog() -> Catalog:
    raw_fields = json.loads((HERE / "fields.json").read_text(encoding="utf-8"))
    fields = {f["key"]: FieldDef.model_validate(f) for f in raw_fields}
    if len(fields) != len(raw_fields):
        raise ValueError("Duplicate field keys in fields.json")
    forms: dict[str, FormDefinition] = {}
    for path in sorted((HERE / "forms").glob("*.json")):
        form = FormDefinition.model_validate_json(path.read_text(encoding="utf-8"))
        if form.id in forms:
            raise ValueError(f"Duplicate form id {form.id}")
        forms[form.id] = form
    return Catalog(fields=fields, forms=forms)
