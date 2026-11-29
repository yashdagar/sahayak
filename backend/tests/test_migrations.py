from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from sahayak.core.db import Base
from sahayak.core.migrations import upgrade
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
