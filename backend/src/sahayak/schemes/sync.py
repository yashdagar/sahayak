import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import delete

from sahayak.core.db import Database
from sahayak.eligibility.schemes import SCHEMES
from sahayak.forms.catalog.schema import Catalog, load_catalog
from sahayak.schemes.models import (
    CatalogField,
    FormDefinitionRow,
    Scheme,
    SchemeDocument,
    SchemeRule,
)

SCHEMES_FILE = Path(__file__).with_name("schemes.json")
# Read by the dialog from the file; not columns of the schemes table.
DIALOG_ONLY = {"rules_from", "documents", "nicknames", "proves", "office_en", "office_hi"}


class DocumentEntry(BaseModel):
    key: str
    label_en: str
    label_hi: str
    required: bool
    made_by_sahayak: bool
    when_en: str | None = None
    when_hi: str | None = None


class SchemeEntry(BaseModel):
    id: str
    name_en: str
    name_hi: str
    shape: Literal["household", "certificate", "individual"]
    state: str
    department_en: str
    department_hi: str
    issued_by_en: str
    issued_by_hi: str
    applicant_en: str
    applicant_hi: str
    benefit_en: str
    benefit_hi: str
    fee_rupees: int | None
    portal_url: str
    source_url: str
    exclusive_group: str | None
    requires: list[str]
    form_id: str | None
    rules_from: Literal["engine", "form", "none"]
    documents: list[DocumentEntry]
    nicknames: list[str] = []
    proves: list[str] = []
    office_en: str | None = None
    office_hi: str | None = None


@dataclass(frozen=True)
class Synced:
    schemes: int
    rules: int
    documents: int
    fields: int
    forms: int


def load_schemes(path: Path = SCHEMES_FILE) -> list[SchemeEntry]:
    return [SchemeEntry.model_validate(s) for s in json.loads(path.read_text(encoding="utf-8"))]


def _plain(value: object) -> object:
    return value.value if isinstance(value, StrEnum) else value


def rules_for(entry: SchemeEntry, catalog: Catalog) -> list[dict[str, Any]]:
    if entry.rules_from == "engine":
        scheme = next(s for s in SCHEMES if s.id == entry.id)
        return [
            {
                "field_key": c.field,
                "op": c.op,
                "value": _plain(c.value),
                "only_if_area": _plain(c.only_if_area),
                "reason_en": c.reason_en,
                "reason_hi": c.reason_hi,
            }
            for c in scheme.conditions
        ]
    if entry.rules_from == "form" and entry.form_id:
        return [
            {"field_key": c.key, "op": c.effect, "value": c.threshold}
            for c in catalog.forms[entry.form_id].eligibility
        ]
    return []


async def sync_reference_data(db: Database) -> Synced:
    catalog = load_catalog()
    entries = load_schemes()
    rules = documents = 0
    async with db.sessions() as session:
        for field in catalog.fields.values():
            await session.merge(
                CatalogField(
                    key=field.key,
                    label_en=field.label_en,
                    label_hi=field.label_hi,
                    type=field.type.value,
                    owner=field.owner.value,
                    storage=field.storage.value,
                    choices=[c.model_dump() for c in field.choices],
                    proof_en=field.proof_en,
                    proof_hi=field.proof_hi,
                )
            )
        for entry in entries:
            await session.merge(Scheme(**entry.model_dump(exclude=DIALOG_ONLY)))
            await session.execute(delete(SchemeRule).where(SchemeRule.scheme_id == entry.id))
            await session.execute(
                delete(SchemeDocument).where(SchemeDocument.scheme_id == entry.id)
            )
            for position, rule in enumerate(rules_for(entry, catalog), start=1):
                session.add(SchemeRule(scheme_id=entry.id, position=position, **rule))
                rules += 1
            for position, doc in enumerate(entry.documents, start=1):
                session.add(
                    SchemeDocument(
                        scheme_id=entry.id,
                        position=position,
                        document_key=doc.key,
                        **doc.model_dump(exclude={"key"}),
                    )
                )
                documents += 1
        await session.flush()
        for form in catalog.forms.values():
            await session.merge(
                FormDefinitionRow(
                    id=form.id,
                    version=form.version,
                    scheme_id=form.scheme_id,
                    state=form.state,
                    title_en=form.title_en,
                    title_hi=form.title_hi,
                    portal_url=form.portal_url,
                    applies_to=form.applies_to.value,
                    verified=form.source.verified,
                    source_url=form.source.url,
                    definition=form.model_dump(mode="json"),
                )
            )
        await session.commit()
    return Synced(
        schemes=len(entries),
        rules=rules,
        documents=documents,
        fields=len(catalog.fields),
        forms=len(catalog.forms),
    )
