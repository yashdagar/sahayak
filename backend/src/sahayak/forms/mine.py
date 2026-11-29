from datetime import datetime
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from sahayak.auth.routes import CurrentUser
from sahayak.dialog.routes import SessionDep
from sahayak.forms import flow
from sahayak.forms.definitions import FORMS
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.models import Application

router = APIRouter(prefix="/api/applications", tags=["forms"])


class ApplicationSummary(BaseModel):
    id: str
    conversation_id: str
    scheme_id: str
    title_en: str
    title_hi: str
    status: str
    reference: str | None
    created_at: datetime
    updated_at: datetime


class ApplicationDetail(BaseModel):
    id: str
    conversation_id: str
    created_at: datetime
    updated_at: datetime
    application: dict[str, Any]


def _summary(row: Application) -> ApplicationSummary:
    state = ApplicationState.model_validate(row.state)
    spec = FORMS.get(row.scheme_id)
    return ApplicationSummary(
        id=row.id,
        conversation_id=row.conversation_id,
        scheme_id=row.scheme_id,
        title_en=spec.title_en if spec else row.scheme_id,
        title_hi=spec.title_hi if spec else row.scheme_id,
        status=state.status,
        reference=state.reference,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("")
async def my_applications(user: CurrentUser, session: SessionDep) -> list[ApplicationSummary]:
    rows = await session.scalars(
        select(Application)
        .where(Application.user_id == user.id)
        .order_by(Application.created_at.desc())
    )
    return [_summary(row) for row in rows]


@router.get("/{application_id}")
async def my_application(
    application_id: str, user: CurrentUser, session: SessionDep
) -> ApplicationDetail:
    row = await session.get(Application, application_id)
    if row is None or row.user_id != user.id:
        raise FlowError(404, "There is no such application.", "ऐसा कोई आवेदन नहीं है।")
    return ApplicationDetail(
        id=row.id,
        conversation_id=row.conversation_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
        application=flow.snapshot(ApplicationState.model_validate(row.state)),
    )
