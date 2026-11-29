from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.auth.routes import CurrentUser
from sahayak.core.db import get_session
from sahayak.dialog.events import Event
from sahayak.dialog.routes import EventOut, owned_conversation, record_events, stored_state
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.models import Application
from sahayak.forms.start import (
    cancel_active,
    consent_to,
    open_application_for,
    require_active,
    set_active_values,
)

router = APIRouter(prefix="/api/conversations/{conversation_id}/application", tags=["forms"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
Clock = Callable[[], datetime]


def system_clock() -> datetime:
    return datetime.now(UTC)


def get_clock(request: Request) -> Clock:
    clock: Clock = getattr(request.app.state, "clock", system_clock)
    return clock


ClockDep = Annotated[Clock, Depends(get_clock)]


class StartRequest(BaseModel):
    scheme_id: str = Field(min_length=1, max_length=64)


class ValuesRequest(BaseModel):
    values: dict[str, Any] = Field(min_length=1, max_length=40)


class ConsentRequest(BaseModel):
    agree: bool


class ApplicationOut(BaseModel):
    id: str
    application: dict[str, Any]
    events: list[EventOut]


def flow_error(exc: FlowError) -> JSONResponse:
    body: dict[str, Any] = {"detail": exc.en, "detail_hi": exc.hi}
    if exc.field:
        body["field"] = exc.field
    return JSONResponse(body, status_code=exc.status)


async def _save(
    session: AsyncSession,
    conversation_id: str,
    user_id: str,
    application: Application,
    state: ApplicationState,
    events: list[Event],
) -> ApplicationOut:
    conversation = await owned_conversation(session, conversation_id, user_id)
    out = await record_events(session, conversation, events)
    return ApplicationOut(id=application.id, application=flow.snapshot(state), events=out)


@router.post("", status_code=status.HTTP_201_CREATED)
async def start_application(
    conversation_id: str,
    body: StartRequest,
    user: CurrentUser,
    session: SessionDep,
) -> ApplicationOut:
    conversation = await owned_conversation(session, conversation_id, user.id, lock=True)
    stored = stored_state(conversation).session
    person = stored.subject
    names = {
        "full_name_hi": (person.name_hi if person else None) or user.name,
        "full_name_en": (person.name_en if person else None) or user.name,
    }
    application, state, events = await open_application_for(
        session,
        conversation_id=conversation_id,
        user_id=user.id,
        confirmed=stored.confirmed,
        scheme_id=body.scheme_id,
        names=names,
    )
    return await _save(session, conversation_id, user.id, application, state, events)


@router.get("")
async def get_application(
    conversation_id: str, user: CurrentUser, session: SessionDep
) -> dict[str, Any]:
    await owned_conversation(session, conversation_id, user.id)
    application = await require_active(session, conversation_id)
    return flow.snapshot(ApplicationState.model_validate(application.state))


@router.put("/values")
async def put_values(
    conversation_id: str,
    body: ValuesRequest,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id, lock=True)
    today: date = clock().date()
    application, state, events = await set_active_values(
        session, conversation_id, body.values, today
    )
    return await _save(session, conversation_id, user.id, application, state, events)


@router.post("/consent")
async def give_consent(
    conversation_id: str,
    body: ConsentRequest,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id, lock=True)
    application, state, events = await consent_to(session, conversation_id, body.agree, clock())
    return await _save(session, conversation_id, user.id, application, state, events)


@router.post("/cancel")
async def cancel_application(
    conversation_id: str, user: CurrentUser, session: SessionDep
) -> ApplicationOut:
    await owned_conversation(session, conversation_id, user.id, lock=True)
    application, state, events = await cancel_active(session, conversation_id)
    return await _save(session, conversation_id, user.id, application, state, events)
