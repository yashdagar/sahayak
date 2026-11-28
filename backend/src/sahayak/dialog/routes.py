from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth.routes import CurrentUser
from sahayak.core.db import get_session
from sahayak.dialog.engine import DialogState, Event, Phase, start, step, view
from sahayak.dialog.models import Conversation, ConversationEvent
from sahayak.dialog.understanding import Extraction, Understander

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]


class TurnRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class EventOut(BaseModel):
    seq: int
    type: str
    at: datetime
    payload: dict[str, Any]


class ConversationOut(BaseModel):
    id: str
    phase: Phase
    profile: dict[str, Any]
    unknown: list[str]
    last_seq: int


class EventsOut(BaseModel):
    conversation: ConversationOut
    events: list[EventOut]


def _summary(conversation: Conversation) -> ConversationOut:
    state = DialogState.model_validate(conversation.state)
    return ConversationOut(
        id=conversation.id,
        phase=state.phase,
        profile=state.profile.model_dump(mode="json", exclude_none=True),
        unknown=state.unknown,
        last_seq=conversation.last_seq,
    )


async def owned_conversation(
    session: AsyncSession, conversation_id: str, user_id: str
) -> Conversation:
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None or conversation.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found.")
    return conversation


async def record_events(
    session: AsyncSession, conversation: Conversation, state: DialogState, events: list[Event]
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
    conversation.state = state.model_dump(mode="json")
    await session.commit()
    return [EventOut(seq=r.seq, type=r.type, at=r.created_at, payload=r.payload) for r in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_conversation(user: CurrentUser, session: SessionDep) -> EventsOut:
    state, events = start()
    conversation = Conversation(user_id=user.id, state=state.model_dump(mode="json"), last_seq=0)
    session.add(conversation)
    await session.flush()
    out = await record_events(session, conversation, state, events)
    return EventsOut(conversation=_summary(conversation), events=out)


@router.post("/{conversation_id}/turns")
async def take_turn(
    conversation_id: str,
    body: TurnRequest,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
) -> EventsOut:
    conversation = await owned_conversation(session, conversation_id, user.id)
    current = DialogState.model_validate(conversation.state)
    understander: Understander = request.app.state.understander
    closed = current.phase in {Phase.done, Phase.cancelled}
    extraction = Extraction() if closed else await understander.understand(body.text, view(current))
    state, events = step(current, extraction)
    out = await record_events(session, conversation, state, events)
    return EventsOut(conversation=_summary(conversation), events=out)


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
    return EventsOut(conversation=_summary(conversation), events=events)
