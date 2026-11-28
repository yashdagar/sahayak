from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from sahayak.core.db import Base
from sahayak.core.migrations import alembic_config, upgrade
from sahayak.core.models import load_models


def sqlite_urls(tmp_path: Path) -> tuple[str, str]:
    path = tmp_path / "migrated.db"
    return f"sqlite+aiosqlite:///{path}", f"sqlite:///{path}"


def test_migrations_build_exactly_the_schema_the_models_declare(tmp_path: Path) -> None:
    async_url, sync_url = sqlite_urls(tmp_path)
    upgrade(async_url)
    load_models()
    with create_engine(sync_url).connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == []


def test_downgrading_to_base_removes_every_table(tmp_path: Path) -> None:
    async_url, sync_url = sqlite_urls(tmp_path)
    upgrade(async_url)
    command.downgrade(alembic_config(async_url), "base")
    assert inspect(create_engine(sync_url)).get_table_names() == ["alembic_version"]


def test_upgrading_twice_is_harmless(tmp_path: Path) -> None:
    async_url, sync_url = sqlite_urls(tmp_path)
    upgrade(async_url)
    upgrade(async_url)
    assert "users" in inspect(create_engine(sync_url)).get_table_names()
