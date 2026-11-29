import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.agents.context import TurnContext
from sahayak.agents.flow import build_machine
from sahayak.agents.session import Stored
from sahayak.agents.tools import Confirm, RecordFacts, Tool
from sahayak.auth.models import User
from sahayak.auth.security import hash_password
from sahayak.auth.service import self_person
from sahayak.core.config import Settings
from sahayak.core.db import Database
from sahayak.dialog.models import Conversation, ConversationEvent
from sahayak.dialog.routes import NOT_STORED
from sahayak.people.directory import DbPeople
from sahayak.people.models import HouseholdMemberRow, HouseholdRow, PersonRow

DEMO_FILE = Path(__file__).with_name("demo.json")


class DemoTurn(BaseModel):
    """One user turn, written as the tool call the model would have made."""

    facts: dict[str, Any] = {}
    reply: Literal["yes", "no"] | None = None

    def call(self) -> Tool:
        if self.reply is not None:
            return Confirm(tool="confirm", answer=self.reply)
        return RecordFacts(tool="record_facts", about="subject", facts=self.facts)


class DemoMember(BaseModel):
    name: str
    relation: str
    head: bool = False


class DemoHousehold(BaseModel):
    members: list[DemoMember]
    data: dict[str, Any] = {}


class DemoAccount(BaseModel):
    name: str
    email: str
    password: str
    conversation: list[DemoTurn] = []
    household: DemoHousehold | None = None


class Demo(BaseModel):
    accounts: list[DemoAccount]


def load_demo(path: Path = DEMO_FILE) -> Demo:
    return Demo.model_validate(json.loads(path.read_text()))


async def _add_conversation(session: AsyncSession, user: User, turns: list[DemoTurn]) -> None:
    machine = build_machine()
    conversation = Conversation(
        user_id=user.id, state=Stored(state=machine.initial).model_dump(mode="json"), last_seq=0
    )
    session.add(conversation)
    await session.flush()
    ctx = TurnContext(
        conversation_id=conversation.id,
        user_id=user.id,
        user_text=None,
        people=DbPeople(session, user.id),
    )
    state = (await machine.run(None, ctx)).state
    for turn in turns:
        ctx.tool_call = turn.call()
        state = (await machine.run(state, ctx)).state
    for event in ctx.events:
        if event.type in NOT_STORED:
            continue
        conversation.last_seq += 1
        session.add(
            ConversationEvent(
                conversation_id=conversation.id,
                seq=conversation.last_seq,
                type=event.type,
                payload=event.payload,
            )
        )
    stored = Stored(state=state, session=ctx.session, memory=ctx.memory)
    conversation.state = stored.model_dump(mode="json")
    conversation.subject_person_id = ctx.session.subject.person_id if ctx.session.subject else None


async def _add_household(
    session: AsyncSession, user: User, own: PersonRow, household: DemoHousehold
) -> None:
    row = HouseholdRow(account_id=user.id, data=household.data)
    session.add(row)
    await session.flush()
    for member in household.members:
        if member.relation == "self":
            person = own
        else:
            person = PersonRow(
                account_id=user.id,
                display_name_en=member.name,
                relation=member.relation,
                is_self=False,
            )
            session.add(person)
            await session.flush()
        session.add(
            HouseholdMemberRow(
                household_id=row.id,
                person_id=person.id,
                relation_to_head="self" if member.head else member.relation,
                is_head=member.head,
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
            own = self_person(user)
            session.add(own)
            await session.flush()
            if account.household is not None:
                await _add_household(session, user, own, account.household)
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
