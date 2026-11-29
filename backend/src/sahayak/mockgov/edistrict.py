from datetime import UTC, datetime
from html import escape
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.core.db import get_session
from sahayak.forms.definitions import FORMS, FormField
from sahayak.mockgov import captcha, html, state
from sahayak.mockgov.sspy import steps_html

SITE = "edistrict.up.gov.in"
BASE = f"/api/mockgov/{SITE}/edistrict/Certificate"
router = APIRouter(prefix=BASE, tags=["mockgov"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
SCHEME = "up_income_certificate"
HIDDEN = {"aadhaar_number"}


def now_of(request: Request) -> datetime:
    return getattr(request.app.state, "clock", lambda: datetime.now(UTC))()


def fields() -> list[FormField]:
    return [f for f in FORMS[SCHEME].fields if f.id not in HIDDEN and not f.at_portal]


def apply_form(token: str, values: dict[str, str], errors: list[str]) -> HTMLResponse:
    shown = "".join(f"<div class='err'>{escape(e)}</div>" for e in errors)
    rows = "".join(
        html.row(
            f"{escape(f.label_en)} ({escape(f.label_hi)})", html.text(f.id, values.get(f.id, ""))
        )
        for f in fields()
    )
    rows += html.captcha_row(BASE, token)
    body = (
        f"{shown}<form method='post' enctype='multipart/form-data' action='{BASE}/IncomeCertificateApplication.aspx'>"
        f"{html.webforms_hidden()}<table class='f'>{rows}"
        "<tr><td class='l'>Aadhaar copy (file)</td><td><input type='file' name='file_aadhaar'></td></tr>"
        "<tr><td class='l'>Income declaration (file)</td><td><input type='file' name='file_declaration'></td></tr>"
        "</table><p><input class='btn' type='submit' name='btnSubmit' value='Submit / जमा करें'></p></form>"
    )
    return html.page("Income certificate application", SITE, body)


@router.get("/Captcha.ashx")
async def captcha_image(request: Request, t: str) -> Response:
    image = await captcha.image_of(request.app.state.redis, t)
    if image is None:
        return Response(status_code=404)
    return Response(image, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/IncomeCertificateApplication.aspx", response_class=HTMLResponse)
async def apply_page(request: Request) -> HTMLResponse:
    return apply_form(await captcha.issue(request.app.state.redis), {}, [])


@router.post("/IncomeCertificateApplication.aspx", response_class=HTMLResponse)
async def apply_post(request: Request, session: SessionDep) -> HTMLResponse:
    data = await request.form()
    values = {k: str(v) for k, v in data.items() if not hasattr(v, "filename")}
    redis = request.app.state.redis
    errors = [
        f"{f.label_en} is required."
        for f in fields()
        if f.id in {"full_name_en", "father_name_en", "mobile"} and not values.get(f.id, "").strip()
    ]
    if not await captcha.check(redis, values.get("hd_captcha", ""), values.get("txt_captcha", "")):
        errors.append("The letters you typed do not match the picture.")
    if errors:
        return apply_form(await captcha.issue(redis), values, errors)
    key_values = {f.id: values[f.id] for f in fields() if values.get(f.id)}
    row = await state.register(
        session,
        site="edistrict",
        scheme=SCHEME,
        data={"values": key_values},
        mobile=values.get("mobile"),
        now=now_of(request),
        number=values.get("sahayak_ref") or None,
    )
    await session.commit()
    body = (
        f"<p class='ok'>Application submitted. Application number: "
        f"<span id='lblAppNo'>{escape(row.registration_no)}</span></p>"
        f"<p><a href='{BASE}/ApplicationStatus.aspx'>Check status</a></p>"
    )
    return html.page("Application submitted", SITE, body)


@router.get("/ApplicationStatus.aspx", response_class=HTMLResponse)
async def status_page(request: Request) -> HTMLResponse:
    token = await captcha.issue(request.app.state.redis)
    rows = html.row("Application number", html.text("txtAppNo")) + html.captcha_row(
        BASE, token, "txtCaptcha"
    )
    body = (
        f"<form method='post' action='{BASE}/ApplicationStatus.aspx'>{html.webforms_hidden()}"
        f"<table class='f'>{rows}</table>"
        "<p><input class='btn' type='submit' name='btnSearch' value='Search'></p></form>"
    )
    return html.page("Application status", SITE, body)


@router.post("/ApplicationStatus.aspx", response_class=HTMLResponse)
async def status_post(request: Request, session: SessionDep) -> HTMLResponse:
    data = await request.form()
    redis = request.app.state.redis
    ok = await captcha.check(
        redis, str(data.get("hd_captcha", "")), str(data.get("txtCaptcha", ""))
    )
    row = await state.find(session, str(data.get("txtAppNo", ""))) if ok else None
    if row is None or row.site != "edistrict":
        return html.page(
            "Application status",
            SITE,
            "<div class='err'>Not found, or the letters did not match.</div>",
        )
    line = await state.timeline(
        row, request.app.state.settings.portal_mock_step_seconds, now_of(request)
    )
    extra = ""
    if "first_payment" in line.reached:
        extra = (
            f"<p class='ok'>Certificate ID: <b>{state.certificate_id(row.registration_no)}</b></p>"
        )
    body = (
        f"<p>Application: <b>{escape(row.registration_no)}</b></p>{steps_html(line.steps)}{extra}"
    )
    return html.page("Application status", SITE, body)
