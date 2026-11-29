from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.agents.applications import Clock, DbApplications, system_clock
from sahayak.agents.context import TurnContext
from sahayak.agents.llm import LanguageModel
from sahayak.agents.machine import StateMachine, TurnResult
from sahayak.agents.pipeline import TurnPipeline
from sahayak.agents.session import Stored, app_facts, app_profile
from sahayak.auth.routes import CurrentUser
from sahayak.core.db import get_session
from sahayak.dialog.events import Event
from sahayak.dialog.models import Conversation, ConversationEvent
from sahayak.dialog.understanding import NO_LLM_KEY, UnderstandingUnavailable
from sahayak.memory.store import MemoryStore
from sahayak.people.directory import DbPeople
from sahayak.portal.adapter import PortalAdapter

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
# Hops between states are internal; the saved state already says where the turn ended.
NOT_STORED = frozenset({"agent.transition"})


class TurnAction(BaseModel):
    type: Literal["choose", "change"]
    ordinal: int | None = Field(default=None, ge=0, le=20)
    field: str | None = Field(default=None, max_length=40)


class TurnRequest(BaseModel):
    text: str = Field(max_length=1000)
    stt_confidence: float | None = Field(default=None, ge=0, le=1)
    action: TurnAction | None = None


class EventOut(BaseModel):
    seq: int
    type: str
    at: datetime
    payload: dict[str, Any]


class ConversationOut(BaseModel):
    id: str
    phase: str
    state: str
    profile: dict[str, Any]
    unknown: list[str]
    last_seq: int


class EventsOut(BaseModel):
    conversation: ConversationOut
    events: list[EventOut]


def stored_state(conversation: Conversation) -> Stored:
    return Stored.load(conversation.state)


def summary(conversation: Conversation) -> ConversationOut:
    stored = stored_state(conversation)
    return ConversationOut(
        id=conversation.id,
        phase=stored.phase,
        state=stored.state,
        profile=app_profile(stored.session),
        unknown=list(app_facts(dict.fromkeys(stored.session.unknown))),
        last_seq=conversation.last_seq,
    )


async def owned_conversation(
    session: AsyncSession, conversation_id: str, user_id: str, *, lock: bool = False
) -> Conversation:
    query = select(Conversation).where(Conversation.id == conversation_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    conversation = await session.scalar(query)
    if conversation is None or conversation.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found.")
    return conversation


async def record_events(
    session: AsyncSession,
    conversation: Conversation,
    events: list[Event],
    stored: Stored | None = None,
) -> list[EventOut]:
    rows = []
    for event in events:
        conversation.last_seq += 1
        row = ConversationEvent(
            conversation_id=conversation.id,
            seq=conversation.last_seq,
            type=event.type,
            payload=event.payload,
        )
        session.add(row)
        rows.append(row)
    if stored is not None:
        conversation.state = stored.model_dump(mode="json")
        person = stored.session.subject
        conversation.subject_person_id = person.person_id if person else None
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Another turn changed this conversation. Try again."
        ) from exc
    return [EventOut(seq=r.seq, type=r.type, at=r.created_at, payload=r.payload) for r in rows]


class ConversationCheckpoint:
    """Step 6 of the pipeline: the session and the turn's events are saved in one commit."""

    def __init__(self, session: AsyncSession, conversation: Conversation) -> None:
        self.session = session
        self.conversation = conversation
        self.saved: list[EventOut] = []

    async def save(self, result: TurnResult, ctx: TurnContext) -> None:
        stored = Stored(state=result.state, session=ctx.session, memory=ctx.memory)
        events = [e for e in ctx.events if e.type not in NOT_STORED]
        self.saved = await record_events(self.session, self.conversation, events, stored)


def machine_of(request: Request) -> StateMachine:
    machine: StateMachine = request.app.state.machine
    return machine


def clock_of(request: Request) -> Clock:
    clock: Clock = getattr(request.app.state, "clock", system_clock)
    return clock


def context_for(
    session: AsyncSession,
    conversation: Conversation,
    user_id: str,
    text: str | None,
    clock: Clock = system_clock,
    portal: PortalAdapter | None = None,
    collect_documents: bool = False,
    memory_store: MemoryStore | None = None,
) -> TurnContext:
    stored = stored_state(conversation)
    return TurnContext(
        conversation_id=conversation.id,
        user_id=user_id,
        user_text=text,
        memory=stored.memory,
        session=stored.session,
        people=DbPeople(session, user_id),
        applications=DbApplications(session, conversation.id, user_id, clock),
        portal=portal,
        collect_documents=collect_documents,
        memory_store=memory_store,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_conversation(
    request: Request, user: CurrentUser, session: SessionDep
) -> EventsOut:
    machine = machine_of(request)
    conversation = Conversation(
        user_id=user.id, state=Stored(state=machine.initial).model_dump(mode="json"), last_seq=0
    )
    session.add(conversation)
    await session.flush()
    checkpoint = ConversationCheckpoint(session, conversation)
    ctx = context_for(
        session,
        conversation,
        user.id,
        None,
        clock_of(request),
        request.app.state.portal,
        request.app.state.settings.collect_documents,
        request.app.state.memory,
    )
    await checkpoint.save(await machine.run(None, ctx), ctx)
    return EventsOut(conversation=summary(conversation), events=checkpoint.saved)


@router.post("/{conversation_id}/turns")
async def take_turn(
    conversation_id: str,
    body: TurnRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
) -> EventsOut:
    conversation = await owned_conversation(session, conversation_id, user.id, lock=True)
    machine = machine_of(request)
    current = stored_state(conversation)
    checkpoint = ConversationCheckpoint(session, conversation)
    ctx = context_for(
        session,
        conversation,
        user.id,
        body.text,
        clock_of(request),
        request.app.state.portal,
        request.app.state.settings.collect_documents,
        request.app.state.memory,
    )
    if body.action is not None:
        ctx.action = body.action.model_dump(exclude_none=True)
    if current.closed:
        await checkpoint.save(await machine.run(current.state, ctx), ctx)
    else:
        model: LanguageModel | None = request.app.state.model
        if model is None:
            raise UnderstandingUnavailable(NO_LLM_KEY)
        pipeline = TurnPipeline(machine, model, checkpoint=checkpoint)
        await pipeline.run(current.state, ctx, stt_confidence=body.stt_confidence)
    return EventsOut(conversation=summary(conversation), events=checkpoint.saved)


@router.get("/{conversation_id}/events")
async def replay_events(
    conversation_id: str,
    user: CurrentUser,
    session: SessionDep,
    after: Annotated[int, Query(ge=0)] = 0,
) -> EventsOut:
    conversation = await owned_conversation(session, conversation_id, user.id)
    rows = await session.scalars(
        select(ConversationEvent)
        .where(ConversationEvent.conversation_id == conversation.id, ConversationEvent.seq > after)
        .order_by(ConversationEvent.seq)
    )
    events = [EventOut(seq=r.seq, type=r.type, at=r.created_at, payload=r.payload) for r in rows]
    return EventsOut(conversation=summary(conversation), events=events)
