import hashlib
import secrets
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.mockgov.models import MockRegistration
from sahayak.portal.adapter import Filed, Timeline
from sahayak.portal.mock import MockPortal

SCHEME_OF = {
    "OldAgePension": "up_old_age_pension",
    "WidowPension": "up_widow_pension",
    "HandicapPension": "up_disability_pension",
}
PREFIX = {"sspy": "SSPY", "edistrict": "EDUP", "nfsa": "UPRC"}


def make_number(site: str, now: datetime) -> str:
    return f"{PREFIX[site]}{now:%y%m%d}{secrets.randbelow(1_000_000):06d}"


def certificate_id(registration_no: str) -> str:
    return "EDUP" + hashlib.sha256(registration_no.encode()).hexdigest()[:8].upper()


def aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


async def register(
    session: AsyncSession,
    *,
    site: str,
    scheme: str,
    data: dict[str, Any],
    mobile: str | None,
    now: datetime,
    number: str | None = None,
) -> MockRegistration:
    chosen = number or make_number(site, now)
    existing = await find(session, chosen)
    if existing is not None:
        return existing
    row = MockRegistration(
        site=site, scheme=scheme, registration_no=chosen, mobile=mobile, data=data, created_at=now
    )
    session.add(row)
    await session.flush()
    return row


async def find(session: AsyncSession, registration_no: str) -> MockRegistration | None:
    return await session.scalar(
        select(MockRegistration).where(MockRegistration.registration_no == registration_no.strip())
    )


async def timeline(row: MockRegistration, step_seconds: float, now: datetime) -> Timeline:
    filed = Filed(
        reference=row.registration_no, scheme_id=row.scheme, submitted_at=aware(row.created_at)
    )
    return await MockPortal(step_seconds).status(filed, now)


DEMO_CARD = "UPRC2026000001"


async def ensure_demo_card(session: AsyncSession, now: datetime) -> None:
    if await find(session, DEMO_CARD) is None:
        await register(
            session,
            site="nfsa",
            scheme="up_ration_card",
            data={"form": {"name": "Kamla Devi"}},
            mobile="9876543210",
            now=now.replace(year=now.year - 1),
            number=DEMO_CARD,
        )
