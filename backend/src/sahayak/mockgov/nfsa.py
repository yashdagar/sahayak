from datetime import UTC, datetime
from html import escape
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.core.db import get_session
from sahayak.mockgov import captcha, html, state
from sahayak.mockgov.sspy import steps_html

SITE = "nfsa.up.gov.in"
BASE = f"/api/mockgov/{SITE}/Food"
router = APIRouter(prefix=BASE, tags=["mockgov"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
PAGE = f"{BASE}/TrackingRationCard/TrackApplication.aspx"


def now_of(request: Request) -> datetime:
    return getattr(request.app.state, "clock", lambda: datetime.now(UTC))()


def form(token: str, values: dict[str, str], note: str = "", error: str = "") -> HTMLResponse:
    shown = (f"<div class='err'>{escape(error)}</div>" if error else "") + (
        f"<div class='ok'>{escape(note)}</div>" if note else ""
    )
    sent = bool(note)
    rows = (
        html.row("Application number (OTRNo)", html.text("OTRNo", values.get("OTRNo", "")))
        + html.row("Ration card number", html.text("txtRC", values.get("txtRC", "")))
        + html.row("Registered mobile number", html.text("mobileno", values.get("mobileno", "")))
        + html.captcha_row(f"{BASE}/TrackingRationCard", token, "txtCaptcha")
        + (html.row("OTP", html.text("opt-value")) if sent else "")
    )
    buttons = "<input class='btn' type='submit' name='btnOTP' value='Send OTP'> "
    if sent:
        buttons += "<input class='btn' type='submit' name='btnSearch' value='Search / खोजें'>"
    body = (
        f"{shown}<form method='post' action='{PAGE}'>{html.webforms_hidden()}"
        f"<table class='f'>{rows}</table><p>{buttons}</p></form>"
        "<p>Demo: try application number UPRC2026000001 with mobile 9876543210.</p>"
    )
    return html.page("Track ration card application", SITE, body)


@router.get("/TrackingRationCard/Captcha.ashx")
async def captcha_image(request: Request, t: str) -> Response:
    image = await captcha.image_of(request.app.state.redis, t)
    if image is None:
        return Response(status_code=404)
    return Response(image, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/TrackingRationCard/TrackApplication.aspx", response_class=HTMLResponse)
async def track_page(request: Request, session: SessionDep) -> HTMLResponse:
    await state.ensure_demo_card(session, now_of(request))
    await session.commit()
    return form(await captcha.issue(request.app.state.redis), {})


@router.post("/TrackingRationCard/TrackApplication.aspx", response_class=HTMLResponse)
async def track_post(request: Request, session: SessionDep) -> HTMLResponse:
    data = await request.form()
    values = {k: str(v) for k, v in data.items()}
    redis = request.app.state.redis
    settings = request.app.state.settings

    async def again(error: str = "", note: str = "") -> HTMLResponse:
        return form(await captcha.issue(redis), values, note=note, error=error)

    if not await captcha.check(redis, values.get("hd_captcha", ""), values.get("txtCaptcha", "")):
        return await again("The letters you typed do not match.")
    number = values.get("OTRNo") or values.get("txtRC", "")
    row = await state.find(session, number)
    if row is None or row.site != "nfsa" or row.mobile != values.get("mobileno"):
        return await again("No application matches this number and mobile.")
    if "btnOTP" in values:
        return await again(
            note=f"An OTP was sent to the mobile ending {(row.mobile or '')[-4:]} (demo OTP: {settings.mockgov_otp})."
        )
    if values.get("opt-value") != settings.mockgov_otp:
        return await again("The OTP is wrong.")
    line = await state.timeline(row, settings.portal_mock_step_seconds, now_of(request))
    body = f"<p>Application: <b>{escape(row.registration_no)}</b></p>{steps_html(line.steps)}"
    return html.page("Ration card application status", SITE, body)
