from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class DocType(StrEnum):
    aadhaar = "aadhaar"
    bank_passbook = "bank_passbook"
    income_certificate = "income_certificate"
    ration_card = "ration_card"
    death_certificate = "death_certificate"
    photo = "photo"
    age_certificate = "age_certificate"
    affidavit = "affidavit"
    other = "other"
    unknown = "unknown"


class Source(StrEnum):
    qr = "qr"
    ocr = "ocr"
    demo = "demo"
    typed = "typed"


class DocRecord(BaseModel):
    doc: DocType
    source: Source
    name: str | None = None
    father_name: str | None = None
    year_of_birth: int | None = Field(default=None, ge=1880, le=2100)
    gender: str | None = None
    address: str | None = None
    last4: str | None = Field(default=None, pattern=r"^\d{4}$")
    ifsc: str | None = None
    annual_income: int | None = Field(default=None, ge=0)
    issue_date: date | None = None

    @field_validator("last4", mode="before")
    @classmethod
    def only_the_last_four(cls, value: object) -> object:
        digits = "".join(ch for ch in str(value) if ch.isdigit()) if value is not None else ""
        if value is None or not digits:
            return None
        return digits[-4:]

    @property
    def trust(self) -> float:
        return {Source.qr: 1.0, Source.typed: 0.9, Source.demo: 0.9, Source.ocr: 0.7}[self.source]
