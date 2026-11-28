import asyncio
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select

from sahayak.agents.session import Stored
from sahayak.core.config import Settings
from sahayak.core.db import Database
from sahayak.core.migrations import upgrade
from sahayak.dialog.models import Conversation
from sahayak.seed import load_demo, seed, seed_if_enabled
from tests.conftest import MakeClient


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


async def test_demo_accounts_can_log_in_after_seeding(
    tmp_path: Path, make_client: MakeClient
) -> None:
    settings = settings_for(tmp_path, seed_demo_data=True)
    await asyncio.to_thread(upgrade, settings.database_url)
    await seed_if_enabled(settings)
    async with make_client() as client:
        for account in load_demo().accounts:
            response = await client.post(
                "/api/auth/login", json={"email": account.email, "password": account.password}
            )
            assert response.status_code == 200, account.email


async def test_seeded_conversation_resumes_where_the_demo_left_off(tmp_path: Path) -> None:
    settings = settings_for(tmp_path, seed_demo_data=True)
    await asyncio.to_thread(upgrade, settings.database_url)
    await seed_if_enabled(settings)
    db = Database(settings.database_url)
    try:
        async with db.sessions() as session:
            conversation = await session.scalar(select(Conversation))
    finally:
        await db.dispose()
    assert conversation is not None
    stored = Stored.load(conversation.state)
    assert stored.session.subject is not None
    assert stored.session.subject.name_en == "Kamla Devi"
    assert stored.session.subject.name_hi == "कमला देवी"
    assert stored.session.confirmed["age"] == 64
    assert stored.session.confirmed["marital_status"] == "widow"
    assert stored.state == "intake.ask"
    assert conversation.subject_person_id == stored.session.subject.person_id


async def test_seeding_is_skipped_once_any_user_exists(tmp_path: Path) -> None:
    db = await migrated(settings_for(tmp_path))
    try:
        assert await seed(db, load_demo()) is True
        assert await seed(db, load_demo()) is False
    finally:
        await db.dispose()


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


@pytest.mark.parametrize(
    "url",
    ["postgres://u:p@host:5432/db", "postgresql://u:p@host:5432/db"],
)
def test_hosted_database_urls_switch_to_the_async_driver(url: str) -> None:
    settings = Settings(_env_file=None, database_url=url)
    assert settings.database_url == "postgresql+asyncpg://u:p@host:5432/db"


def test_neon_ssl_options_are_translated_for_asyncpg() -> None:
    url = "postgresql://u:p@ep-x.ap-southeast-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    settings = Settings(_env_file=None, database_url=url)
    assert settings.database_url == (
        "postgresql+asyncpg://u:p@ep-x.ap-southeast-1.aws.neon.tech/neondb?ssl=require"
    )
