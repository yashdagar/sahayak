import asyncio
from pathlib import Path
from typing import Any

import pytest

from sahayak.core.config import Settings
from sahayak.core.db import Database
from sahayak.core.migrations import upgrade
from sahayak.seed import seed_if_enabled


def settings_for(tmp_path: Path, **overrides: Any) -> Settings:
    return Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}",
        jwt_secret="test-secret-that-is-long-enough-for-hs256-signing",
        **overrides,
    )


async def migrated(settings: Settings) -> Database:
    await asyncio.to_thread(upgrade, settings.database_url)
    return Database(settings.database_url)


@pytest.mark.parametrize(
    "overrides",
    [{"seed_demo_data": False}, {"seed_demo_data": True, "environment": "production"}],
)
async def test_seeding_never_runs_when_disabled_or_in_production(
    tmp_path: Path, overrides: dict[str, Any]
) -> None:
    settings = settings_for(tmp_path, **overrides)
    await asyncio.to_thread(upgrade, settings.database_url)
    assert await seed_if_enabled(settings) is False


async def test_seeded_son_has_a_household_with_his_mother(tmp_path: Path) -> None:
    from sqlalchemy import select

    from sahayak.people.models import HouseholdMemberRow, PersonRow

    settings = settings_for(tmp_path, seed_demo_data=True)
    db = await migrated(settings)
    assert await seed_if_enabled(settings) is True
    async with db.sessions() as session:
        rows = (
            await session.execute(
                select(PersonRow.display_name_en, HouseholdMemberRow.is_head).join(
                    HouseholdMemberRow, HouseholdMemberRow.person_id == PersonRow.id
                )
            )
        ).all()
    await db.dispose()
    assert sorted(rows) == [("Kamla Devi", False), ("Ramesh Yadav", True)]
