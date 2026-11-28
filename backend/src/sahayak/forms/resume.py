from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from sahayak.auth.routes import CurrentUser
from sahayak.dialog.engine import DialogState, Phase
from sahayak.dialog.models import Conversation, ConversationEvent
from sahayak.dialog.routes import ConversationOut, EventOut, SessionDep, summary
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.routes import active_application

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class CurrentOut(BaseModel):
    conversation: ConversationOut
    application: dict[str, Any] | None
    events: list[EventOut]


@router.get("/current")
async def current_conversation(user: CurrentUser, session: SessionDep) -> CurrentOut:
    conversation = await session.scalar(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
        .limit(1)
    )
    if conversation is None:
        raise FlowError(404, "There is no conversation yet.", "अभी कोई बातचीत नहीं है।")
    application = await active_application(session, conversation.id)
    phase = DialogState.model_validate(conversation.state).phase
    if phase in {Phase.done, Phase.cancelled} and application is None:
        raise FlowError(404, "There is no open conversation.", "कोई खुली बातचीत नहीं है।")
    rows = await session.scalars(
        select(ConversationEvent)
        .where(ConversationEvent.conversation_id == conversation.id)
        .order_by(ConversationEvent.seq)
    )
    return CurrentOut(
        conversation=summary(conversation),
        application=(
            flow.snapshot(ApplicationState.model_validate(application.state))
            if application
            else None
        ),
        events=[EventOut(seq=r.seq, type=r.type, at=r.created_at, payload=r.payload) for r in rows],
    )
