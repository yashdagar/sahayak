from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from sqlalchemy import select

from sahayak.auth.routes import CurrentUser
from sahayak.dialog.routes import SessionDep, owned_conversation
from sahayak.documents.offices import office_for
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, FlowError, Status
from sahayak.forms.models import Application
from sahayak.forms.routes import Clock, get_clock
from sahayak.portal import grievance, pdf
from sahayak.portal.adapter import Filed, PortalAdapter, PortalUnavailable, Step, Timeline
from sahayak.portal.mock import MockPortal
from sahayak.schemes.sync import load_schemes

router = APIRouter(prefix="/api/applications", tags=["portal"])

ClockDep = Annotated[Clock, Depends(get_clock)]


class StatusOut(BaseModel):
    application_id: str
    reference: str
    simulated: bool
    current: str
    document_ready: bool
    certificate_ready: bool
    steps: list[Step]


def portal_of(request: Request) -> PortalAdapter:
    portal: PortalAdapter = request.app.state.portal
    return portal


async def submitted(
    session: SessionDep, application_id: str, user_id: str
) -> tuple[Application, ApplicationState, Filed]:
    row = await session.get(Application, application_id)
    if row is None or row.user_id != user_id:
        raise FlowError(404, "There is no such application.", "ऐसा कोई आवेदन नहीं है।")
    state = ApplicationState.model_validate(row.state)
    if state.status != Status.submitted or state.reference is None:
        raise FlowError(409, "This application has not been sent yet.", "यह आवेदन अभी भेजा नहीं गया।")
    sent = row.updated_at if row.updated_at.tzinfo else row.updated_at.replace(tzinfo=UTC)
    return (
        row,
        state,
        Filed(reference=state.reference, scheme_id=state.scheme_id, submitted_at=sent),
    )


async def timeline_of(request: Request, filed: Filed, now: datetime) -> Timeline:
    try:
        return await portal_of(request).status(filed, now)
    except PortalUnavailable:
        step = request.app.state.settings.portal_mock_step_seconds
        return await MockPortal(step).status(filed, now)


def timeline_ready(timeline: Timeline, scheme_id: str) -> bool:
    return "first_payment" in timeline.reached and scheme_id == "up_income_certificate"


@router.get("/{application_id}/status")
async def application_status(
    application_id: str,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
) -> StatusOut:
    row, state, filed = await submitted(session, application_id, user.id)
    timeline = await timeline_of(request, filed, clock())
    return StatusOut(
        application_id=row.id,
        reference=timeline.reference,
        simulated=timeline.simulated,
        current=timeline.current,
        document_ready=True,
        certificate_ready=timeline_ready(timeline, state.scheme_id),
        steps=timeline.steps,
    )


@router.get("/{application_id}/document", response_model=None)
async def application_document(
    application_id: str,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
    kind: Literal["acknowledgement", "certificate"] = "acknowledgement",
    lang: pdf.Lang = "hi",
) -> Response:
    _, state, filed = await submitted(session, application_id, user.id)
    snapshot = flow.snapshot(state)
    when: datetime = filed.submitted_at
    if kind == "certificate":
        timeline = await timeline_of(request, filed, clock())
        if not timeline_ready(timeline, state.scheme_id):
            return JSONResponse({"code": "not_available"}, status_code=404)
        last = next(s for s in timeline.steps if s.key == "first_payment")
        body = pdf.certificate(snapshot, last.at or when, lang)
    else:
        body = pdf.acknowledgement(snapshot, when, lang)
    return Response(
        body,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{kind}-{state.reference}.pdf"'},
    )


def grievance_letter(
    state: ApplicationState, filed: Filed, body: grievance.GrievanceIn
) -> grievance.Letter:
    snapshot = flow.snapshot(state)
    name = str(state.values.get("full_name_hi") or state.values.get("full_name_en") or "")
    return grievance.draft(
        application_reference=filed.reference,
        title_hi=snapshot["title_hi"],
        title_en=snapshot["title_en"],
        name=name,
        submitted_at=filed.submitted_at,
        category=body.category,
        note=body.note,
        now=filed.submitted_at,
    )


@router.post("/{application_id}/grievance")
async def draft_grievance(
    application_id: str, body: grievance.GrievanceIn, user: CurrentUser, session: SessionDep
) -> grievance.Letter:
    _, state, filed = await submitted(session, application_id, user.id)
    return grievance_letter(state, filed, body)


@router.post("/{application_id}/grievance/letter", response_model=None)
async def grievance_pdf(
    application_id: str,
    body: grievance.GrievanceIn,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
    lang: pdf.Lang = "hi",
) -> Response:
    _, state, filed = await submitted(session, application_id, user.id)
    letter = grievance_letter(state, filed, body)
    document = pdf.grievance(letter.letter_hi, letter.letter_en, letter.reference, clock(), lang)
    return Response(
        document,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="complaint-{letter.reference}.pdf"'},
    )


conversation_router = APIRouter(
    prefix="/api/conversations/{conversation_id}/application", tags=["portal"]
)


def documents_for(scheme_id: str) -> list[tuple[str, str, bool, str, str]]:
    entry = next((e for e in load_schemes() if e.id == scheme_id), None)
    if entry is None:
        return []
    rows = []
    for doc in entry.documents:
        office = office_for(doc.key)
        rows.append(
            (
                doc.label_hi,
                doc.label_en,
                doc.required,
                office.hi if office else "",
                office.en if office else "",
            )
        )
    return rows


@conversation_router.get("/printable", response_model=None)
async def printable_form(
    conversation_id: str,
    user: CurrentUser,
    session: SessionDep,
    clock: ClockDep,
    lang: pdf.Lang = "hi",
) -> Response:
    await owned_conversation(session, conversation_id, user.id)
    row = await session.scalar(
        select(Application)
        .where(
            Application.conversation_id == conversation_id,
            Application.status != Status.cancelled,
        )
        .order_by(Application.created_at.desc())
        .limit(1)
    )
    if row is None:
        raise FlowError(404, "There is no application yet.", "अभी कोई आवेदन नहीं है।")
    state = ApplicationState.model_validate(row.state)
    body = pdf.printable(
        flow.snapshot(state),
        documents_for(state.scheme_id),
        ("पोर्टल अभी नहीं खुल रहा।", "The portal could not be reached."),
        clock(),
        lang,
    )
    return Response(
        body,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="printable-form.pdf"'},
    )
