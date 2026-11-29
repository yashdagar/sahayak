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
