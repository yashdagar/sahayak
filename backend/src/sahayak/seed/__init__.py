import json
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth.models import User
from sahayak.auth.security import hash_password
from sahayak.core.config import Settings
from sahayak.core.db import Database
from sahayak.dialog.engine import start, step
from sahayak.dialog.models import Conversation, ConversationEvent
from sahayak.dialog.understanding import Extraction, Name, Reply
from sahayak.eligibility.schemes import Field

DEMO_FILE = Path(__file__).with_name("demo.json")


class DemoTurn(BaseModel):
    facts: dict[str, Any] = {}
    reply: Reply | None = None
    name: dict[str, str] | None = None

    def extraction(self) -> Extraction:
        return Extraction(
            facts=cast(dict[Field, object], dict(self.facts)),
            reply=self.reply,
            name=Name(**self.name) if self.name else None,
        )


class DemoAccount(BaseModel):
    name: str
    email: str
    password: str
    conversation: list[DemoTurn] = []


class Demo(BaseModel):
    accounts: list[DemoAccount]


def load_demo(path: Path = DEMO_FILE) -> Demo:
    return Demo.model_validate(json.loads(path.read_text()))


async def _add_conversation(session: AsyncSession, user: User, turns: list[DemoTurn]) -> None:
    state, events = start()
    for turn in turns:
        state, more = step(state, turn.extraction())
        events += more
    conversation = Conversation(
        user_id=user.id, state=state.model_dump(mode="json"), last_seq=len(events)
    )
    session.add(conversation)
    await session.flush()
    for seq, event in enumerate(events, start=1):
        session.add(
            ConversationEvent(
                conversation_id=conversation.id, seq=seq, type=event.type, payload=event.payload
            )
        )


async def seed(db: Database, demo: Demo) -> bool:
    async with db.sessions() as session:
        if await session.scalar(select(func.count()).select_from(User)):
            return False
        for account in demo.accounts:
            user = User(
                name=account.name,
                email=account.email,
                password_hash=hash_password(account.password),
            )
            session.add(user)
            await session.flush()
            if account.conversation:
                await _add_conversation(session, user, account.conversation)
        await session.commit()
    return True


async def seed_if_enabled(settings: Settings) -> bool:
    if not settings.seed_demo_data or settings.environment == "production":
        return False
    db = Database(settings.database_url)
    try:
        return await seed(db, load_demo())
    finally:
        await db.dispose()
