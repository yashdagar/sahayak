from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from sahayak.auth.models import utcnow
from sahayak.core.db import Base


class Scheme(Base):
    __tablename__ = "schemes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(200))
    name_hi: Mapped[str] = mapped_column(String(200))
    shape: Mapped[str] = mapped_column(String(16))
    state: Mapped[str] = mapped_column(String(8))
    department_en: Mapped[str] = mapped_column(String(200))
    department_hi: Mapped[str] = mapped_column(String(200))
    issued_by_en: Mapped[str] = mapped_column(String(200))
    issued_by_hi: Mapped[str] = mapped_column(String(200))
    applicant_en: Mapped[str] = mapped_column(String(200))
    applicant_hi: Mapped[str] = mapped_column(String(200))
    benefit_en: Mapped[str] = mapped_column(Text)
    benefit_hi: Mapped[str] = mapped_column(Text)
    fee_rupees: Mapped[int | None] = mapped_column(Integer)
    portal_url: Mapped[str] = mapped_column(String(300))
    source_url: Mapped[str] = mapped_column(String(300))
    exclusive_group: Mapped[str | None] = mapped_column(String(64))
    requires: Mapped[list[str]] = mapped_column(JSON)
    form_id: Mapped[str | None] = mapped_column(String(64))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class SchemeRule(Base):
    __tablename__ = "scheme_rules"
    __table_args__ = (UniqueConstraint("scheme_id", "position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[str] = mapped_column(ForeignKey("schemes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    field_key: Mapped[str] = mapped_column(String(64))
    op: Mapped[str] = mapped_column(String(32))
    value: Mapped[Any] = mapped_column(JSON, nullable=True)
    only_if_area: Mapped[str | None] = mapped_column(String(16))
    reason_en: Mapped[str | None] = mapped_column(Text)
    reason_hi: Mapped[str | None] = mapped_column(Text)


class SchemeDocument(Base):
    __tablename__ = "scheme_documents"
    __table_args__ = (UniqueConstraint("scheme_id", "document_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[str] = mapped_column(ForeignKey("schemes.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    document_key: Mapped[str] = mapped_column(String(64))
    label_en: Mapped[str] = mapped_column(String(200))
    label_hi: Mapped[str] = mapped_column(String(200))
    required: Mapped[bool] = mapped_column(Boolean)
    when_en: Mapped[str | None] = mapped_column(String(200))
    when_hi: Mapped[str | None] = mapped_column(String(200))
    made_by_sahayak: Mapped[bool] = mapped_column(Boolean)


class CatalogField(Base):
    __tablename__ = "field_catalog"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    label_en: Mapped[str] = mapped_column(String(200))
    label_hi: Mapped[str] = mapped_column(String(200))
    type: Mapped[str] = mapped_column(String(16))
    owner: Mapped[str] = mapped_column(String(16))
    storage: Mapped[str] = mapped_column(String(16))
    choices: Mapped[list[dict[str, str]]] = mapped_column(JSON)
    proof_en: Mapped[str | None] = mapped_column(String(200))
    proof_hi: Mapped[str | None] = mapped_column(String(200))


class FormDefinitionRow(Base):
    __tablename__ = "form_definitions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    scheme_id: Mapped[str] = mapped_column(ForeignKey("schemes.id"), index=True)
    state: Mapped[str | None] = mapped_column(String(8))
    title_en: Mapped[str] = mapped_column(Text)
    title_hi: Mapped[str] = mapped_column(Text)
    portal_url: Mapped[str] = mapped_column(String(300))
    applies_to: Mapped[str] = mapped_column(String(16))
    verified: Mapped[bool] = mapped_column(Boolean)
    source_url: Mapped[str] = mapped_column(String(300))
    definition: Mapped[dict[str, Any]] = mapped_column(JSON)
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
