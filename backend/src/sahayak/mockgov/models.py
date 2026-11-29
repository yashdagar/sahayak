import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from sahayak.auth.models import utcnow
from sahayak.core.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class MockRegistration(Base):
    __tablename__ = "mockgov_registrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    site: Mapped[str] = mapped_column(String(32), index=True)
    scheme: Mapped[str] = mapped_column(String(64))
    registration_no: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    mobile: Mapped[str | None] = mapped_column(String(15), index=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
