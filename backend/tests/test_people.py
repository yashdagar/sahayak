import asyncio
from pathlib import Path

from sqlalchemy import create_engine, select, text

from sahayak.core.db import Database
from sahayak.core.migrations import upgrade
from sahayak.people.models import PersonRow
from tests.conftest import MakeClient, signup


async def test_signup_creates_the_self_person(make_client: MakeClient) -> None:
    ctx = make_client()
    client = await ctx.__aenter__()
    try:
        await signup(client)
        async with ctx.app.state.db.sessions() as session:
            people = list(await session.scalars(select(PersonRow)))
    finally:
        await ctx.__aexit__()

    assert len(people) == 1
    assert people[0].is_self and people[0].relation == "self"
    assert people[0].display_name_en == "Kamla Devi"
    assert people[0].display_name_hi is None


def test_the_migration_backfills_a_self_person_for_every_existing_user(tmp_path: Path) -> None:
    url = f"sqlite+aiosqlite:///{tmp_path / 'old.db'}"
    upgrade(url, "0002")
    engine = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, email, name, password_hash, failed_logins, created_at) "
                "VALUES ('u1', 'a@example.com', 'Ramesh', 'x', 0, '2026-11-28')"
            )
        )
    upgrade(url)

    async def people() -> list[PersonRow]:
        db = Database(url)
        try:
            async with db.sessions() as session:
                return list(await session.scalars(select(PersonRow)))
        finally:
            await db.dispose()

    rows = asyncio.run(people())
    assert [(r.account_id, r.display_name_en, r.is_self) for r in rows] == [("u1", "Ramesh", True)]
