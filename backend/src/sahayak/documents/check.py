from collections.abc import Mapping
from datetime import date

from pydantic import BaseModel, Field

from sahayak.documents.names import same_person
from sahayak.documents.records import DocRecord


class Check(BaseModel):
    doc: str
    ok: bool
    matched: list[str] = Field(default_factory=list)
    mismatched: list[str] = Field(default_factory=list)
    source: str


def check_record(record: DocRecord, known: Mapping[str, object], today: date) -> Check:
    matched: list[str] = []
    mismatched: list[str] = []

    def compare(field: str, same: bool) -> None:
        (matched if same else mismatched).append(field)

    name = known.get("full_name_en") or known.get("full_name_hi")
    if record.name and isinstance(name, str):
        compare("name", same_person(record.name, name))
    age = known.get("age")
    if record.year_of_birth and isinstance(age, int) and not isinstance(age, bool):
        compare("age", abs((today.year - record.year_of_birth) - age) <= 1)
    income = known.get("annual_income")
    if record.annual_income is not None and isinstance(income, int):
        compare("annual_income", record.annual_income == income)
    return Check(
        doc=record.doc.value,
        ok=not mismatched,
        matched=matched,
        mismatched=mismatched,
        source=record.source.value,
    )
