import re
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.core.db import get_session
from sahayak.forms import flow
from sahayak.forms.flow import ApplicationState, Status
from sahayak.mockgov import state
from sahayak.portal import pdf

SITE = "apisetu.gov.in"
router = APIRouter(prefix=f"/api/mockgov/{SITE}/edistrictup/v3", tags=["mockgov"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
Clock = Callable[[], datetime]

CERTIFICATES = {
    "incer": "Income Certificate",
    "ctcer": "Caste Certificate",
    "dmcer": "Domicile Certificate",
    "btcer": "Birth Certificate",
    "dtcer": "Death Certificate",
    "dpicr": "Disabled Person Identity Card/ Certificate",
}
DEMO_APPLICATION, DEMO_CERTIFICATE = "DEMO-APP-1", "DEMO-CERT-1"
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def failure(status: int, error: str, description: str) -> JSONResponse:
    return JSONResponse({"error": error, "errorDescription": description}, status_code=status)


def now_of(request: Request) -> datetime:
    clock: Clock = getattr(request.app.state, "clock", lambda: datetime.now(UTC))
    return clock()


def demo_snapshot(title: str) -> dict[str, Any]:
    return {
        "title_hi": title,
        "title_en": title,
        "reference": DEMO_APPLICATION,
        "fields": [
            {
                "label_hi": "नाम",
                "label_en": "Name",
                "section": "applicant",
                "value": "Kamla Devi",
                "filled": True,
            }
        ],
    }


@router.post("/{code}/certificate", response_model=None)
async def certificate(code: str, request: Request, session: SessionDep) -> Response:
    settings = request.app.state.settings
    if code not in CERTIFICATES:
        return failure(404, "url_not_found", "Your API url or path is incorrect")
    client = request.headers.get("X-APISETU-CLIENTID")
    key = request.headers.get("X-APISETU-APIKEY")
    if client != settings.mockgov_client_id or key != settings.mockgov_api_key:
        return failure(401, "invalid_authentication", "Authentication failed")
    try:
        body = await request.json()
    except ValueError:
        return failure(400, "invalid_parameter", "Bad request")
    if not isinstance(body, dict) or "txnId" not in body or "format" not in body:
        return failure(400, "missing_parameter", "Please provide all mandatory parameters")
    if not UUID.match(str(body["txnId"])):
        return failure(400, "invalid_txnid", "The txnId parameter must be in UUID format")
    if body["format"] != "pdf":
        return failure(400, "invalid_format", "The format parameter is invalid")
    params = body.get("certificateParameters") or {}
    application_no, certificate_id = params.get("ApplicationNo"), params.get("CertificateID")
    if not application_no or not certificate_id:
        return failure(400, "missing_parameter", "Please provide all mandatory parameters")
    headers = {"Content-Disposition": f'attachment; filename="{code}-{uuid.uuid4().hex[:8]}.pdf"'}
    if application_no == DEMO_APPLICATION and certificate_id == DEMO_CERTIFICATE:
        title = CERTIFICATES[code]
        return Response(
            pdf.certificate(demo_snapshot(title), now_of(request)),
            media_type="application/pdf",
            headers=headers,
        )
    if code != "incer":
        return failure(404, "record_not_found", "No record found")
    row = await state.find(session, str(application_no))
    if (
        row is None
        or row.site != "edistrict"
        or certificate_id != state.certificate_id(row.registration_no)
    ):
        return failure(404, "record_not_found", "No record found")
    line = await state.timeline(row, settings.portal_mock_step_seconds, now_of(request))
    if "first_payment" not in line.reached:
        return failure(404, "record_not_found", "No record found")
    values = dict(row.data.get("values", {}))
    application = ApplicationState(
        scheme_id=row.scheme,
        status=Status.submitted,
        values=values,
        reference=row.registration_no,
    )
    issued = next(s.at for s in line.steps if s.key == "first_payment") or now_of(request)
    return Response(
        pdf.certificate(flow.snapshot(application), issued),
        media_type="application/pdf",
        headers=headers,
    )
