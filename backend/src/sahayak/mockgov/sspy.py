from collections.abc import Callable
from datetime import UTC, datetime
from html import escape
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from sahayak.core.db import get_session
from sahayak.mockgov import captcha, html, state

SITE = "sspy-up.gov.in"
BASE = f"/api/mockgov/{SITE}"
PUBLIC = f"{BASE}/oap/public_new"
router = APIRouter(prefix=BASE, tags=["mockgov"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
Clock = Callable[[], datetime]

SCHEME_TITLES = {
    "OldAgePension": "Old Age Pension (वृद्धावस्था पेंशन)",
    "WidowPension": "Widow Pension (विधवा पेंशन)",
    "HandicapPension": "Disability Pension (दिव्यांग पेंशन)",
}
FATHER_LABEL = {
    "OldAgePension": "Father's name (पिता का नाम)",
    "HandicapPension": "Father's name (पिता का नाम)",
    "WidowPension": "Husband's name (पति का नाम)",
}
KEY_OF = {
    "txt_name": "full_name_en",
    "txt_dob": "date_of_birth",
    "ddl_gender": "gender",
    "ddl_Area": "area_type",
    "ddl_category": "social_category",
    "ddl_district": "district",
    "ddl_thesil": "tehsil",
    "txt_mobile": "mobile",
    "ddl_bank": "bank_name",
    "ddl_branch": "bank_branch",
    "txt_account_number": "bank_account_number",
    "hidden_ifsc": "ifsc",
}
FATHER_KEY = {
    "OldAgePension": "father_name_en",
    "HandicapPension": "father_name_en",
    "WidowPension": "husband_name_en",
}
REQUIRED = (
    "txt_name",
    "txt_fathers_name",
    "txt_dob",
    "ddl_gender",
    "ddl_Area",
    "ddl_district",
    "ddl_thesil",
    "txt_mobile",
    "ddl_bank",
    "txt_account_number",
    "hidden_ifsc",
)
SKIP_STORED = {
    "__VIEWSTATE",
    "__VIEWSTATEGENERATOR",
    "__EVENTVALIDATION",
    "hd_captcha",
    "txt_captcha",
    "txt_confirm_account_no",
    "txt_mobile_Confirm",
}
GENDERS = [("", "-- select --"), ("male", "Male"), ("female", "Female"), ("other", "Transgender")]
AREAS = [("", "-- select --"), ("rural", "Rural (ग्रामीण)"), ("urban", "Urban (शहरी)")]
CATEGORIES = [
    ("", "-- select --"),
    ("general", "General"),
    ("obc", "OBC"),
    ("sc", "SC"),
    ("st", "ST"),
]
DOCS = [
    ("", "-- select --"),
    ("aadhaar", "Aadhaar card"),
    ("birth", "Birth certificate"),
    ("school", "School certificate"),
]


def now_of(request: Request) -> datetime:
    clock: Clock = getattr(request.app.state, "clock", lambda: datetime.now(UTC))
    return clock()


def form_page(scheme: str, token: str, values: dict[str, str], errors: list[str]) -> HTMLResponse:
    title = SCHEME_TITLES.get(scheme, scheme)
    shown = "".join(f'<div class="err">{escape(e)}</div>' for e in errors)

    def t(name: str, kind: str = "text") -> str:
        return html.text(name, values.get(name, ""), kind)

    rows = "".join(
        [
            html.row("Applicant's name (आवेदक का नाम)", t("txt_name")),
            html.row(FATHER_LABEL.get(scheme, "Father's name"), t("txt_fathers_name")),
            html.row("Date of birth (जन्म तिथि, YYYY-MM-DD)", t("txt_dob")),
            html.row(
                "Gender (लिंग)", html.select("ddl_gender", GENDERS, values.get("ddl_gender", ""))
            ),
            html.row("Area (क्षेत्र)", html.select("ddl_Area", AREAS, values.get("ddl_Area", ""))),
            html.row(
                "Category (वर्ग)",
                html.select("ddl_category", CATEGORIES, values.get("ddl_category", "")),
            ),
            html.row("District (ज़िला)", t("ddl_district")),
            html.row("Tehsil (तहसील)", t("ddl_thesil")),
            html.row("Mobile number (मोबाइल)", t("txt_mobile")),
            html.row("Confirm mobile number", t("txt_mobile_Confirm")),
            html.row("Bank (बैंक)", t("ddl_bank")),
            html.row("Branch (शाखा)", t("ddl_branch")),
            html.row("IFSC", t("hidden_ifsc")),
            html.row("Account number (खाता संख्या)", t("txt_account_number")),
            html.row("Confirm account number", t("txt_confirm_account_no")),
            html.row("Income certificate application no.", t("txt_income_application_no")),
            html.row("Tehsildar's certificate no.", t("txt_certification_by_tehsildaar")),
            html.row(
                "Age proof document", html.select("ddldoctype", DOCS, values.get("ddldoctype", ""))
            ),
            html.row("Age proof (file)", '<input type="file" name="file_age" id="file_age">'),
            html.row(
                "Photo (file)",
                '<input type="file" name="file_upload_photo" id="file_upload_photo">',
            ),
            html.captcha_row(PUBLIC, token),
        ]
    )
    body = (
        f"{shown}<form method='post' enctype='multipart/form-data' action='"
        f"{PUBLIC}/UserRegistrationForm.aspx?Scheme={escape(scheme)}'>{html.webforms_hidden()}"
        f"<input type='hidden' name='penscheme' value='{escape(scheme)}'>"
        f"<table class='f'>{rows}</table>"
        "<p><input class='btn' type='submit' name='saveButton' id='saveButton' value='Save / सुरक्षित करें'>"
        "</p></form>"
    )
    return html.page(f"Registration: {title}", SITE, body)


@router.get("/", response_class=HTMLResponse)
async def home() -> HTMLResponse:
    links = "".join(
        f"<li><a href='{PUBLIC}/UserRegistrationForm.aspx?Scheme={s}'>{t}</a></li>"
        for s, t in SCHEME_TITLES.items()
    )
    body = (
        f"<ul>{links}<li><a href='{PUBLIC}/ApplicationStatus.aspx'>Application status</a></li>"
        f"<li><a href='{PUBLIC}/UserUpdateMobileNo.aspx'>Update mobile number</a></li></ul>"
    )
    return html.page("Samajik Suraksha Pension Yojana (SSPY)", SITE, body)


@router.get("/oap/public_new/Captcha.ashx")
async def captcha_image(request: Request, t: str) -> Response:
    image = await captcha.image_of(request.app.state.redis, t)
    if image is None:
        return Response(status_code=404)
    return Response(image, media_type="image/png", headers={"Cache-Control": "no-store"})


@router.get("/oap/public_new/UserRegistrationForm.aspx", response_class=HTMLResponse)
async def registration_form(request: Request, Scheme: str = "OldAgePension") -> HTMLResponse:
    token = await captcha.issue(request.app.state.redis)
    return form_page(Scheme, token, {}, [])


@router.post("/oap/public_new/UserRegistrationForm.aspx", response_class=HTMLResponse)
async def registration_post(
    request: Request, session: SessionDep, Scheme: str = "OldAgePension"
) -> HTMLResponse:
    form = await request.form()
    values = {k: str(v) for k, v in form.items() if not hasattr(v, "filename")}
    errors = [f"{name} is required." for name in REQUIRED if not values.get(name, "").strip()]
    if values.get("txt_mobile") != values.get("txt_mobile_Confirm"):
        errors.append("The two mobile numbers are not the same.")
    if values.get("txt_account_number") != values.get("txt_confirm_account_no"):
        errors.append("The two account numbers are not the same.")
    mobile = values.get("txt_mobile", "")
    if mobile and not (len(mobile) == 10 and mobile.isdigit() and mobile[0] in "6789"):
        errors.append("Enter a 10 digit mobile number.")
    redis = request.app.state.redis
    if not await captcha.check(redis, values.get("hd_captcha", ""), values.get("txt_captcha", "")):
        errors.append("The letters you typed do not match the picture.")
    if errors:
        token = await captcha.issue(redis)
        return form_page(Scheme, token, values, errors)
    now = now_of(request)
    key_values = {key: values[name] for name, key in KEY_OF.items() if values.get(name)}
    key_values[FATHER_KEY.get(Scheme, "father_name_en")] = values["txt_fathers_name"]
    scheme_id = state.SCHEME_OF.get(Scheme, Scheme)
    row = await state.register(
        session,
        site="sspy",
        scheme=scheme_id,
        data={
            "form": {k: v for k, v in values.items() if k not in SKIP_STORED},
            "values": key_values,
        },
        mobile=mobile,
        now=now,
        number=values.get("sahayak_ref") or None,
    )
    await session.commit()
    last4 = values["txt_account_number"][-4:]
    body = (
        f"<p class='ok'>Your application was saved. Registration number: "
        f"<span id='lblRegNo'>{escape(row.registration_no)}</span></p>"
        f"<p>Name: {escape(values['txt_name'])}<br>Account ending: {escape(last4)}</p>"
        f"<p><a href='{PUBLIC}/ApplicationStatus.aspx'>Check status</a></p>"
    )
    return html.page("Registration saved", SITE, body)


def status_form(token: str, error: str = "") -> HTMLResponse:
    shown = f"<div class='err'>{escape(error)}</div>" if error else ""
    rows = html.row("Registration number", html.text("txtregno")) + html.captcha_row(
        PUBLIC, token, "txtCaptcha"
    )
    body = (
        f"{shown}<form method='post' action='{PUBLIC}/ApplicationStatus.aspx'>"
        f"{html.webforms_hidden()}<table class='f'>{rows}</table>"
        "<p><input class='btn' type='submit' name='btnSearch' value='Search / खोजें'></p></form>"
    )
    return html.page("Application status", SITE, body)


@router.get("/oap/public_new/ApplicationStatus.aspx", response_class=HTMLResponse)
async def status_page(request: Request) -> HTMLResponse:
    return status_form(await captcha.issue(request.app.state.redis))


def steps_html(items: list[Any]) -> str:
    return (
        "<ol class='steps'>"
        + "".join(
            f"<li class='{'done' if s.done else ''}'>{escape(s.label_en)} / {escape(s.label_hi)}"
            f"{' - ' + s.at.strftime('%d-%m-%Y %H:%M') if s.at else ''}</li>"
            for s in items
        )
        + "</ol>"
    )


@router.post("/oap/public_new/ApplicationStatus.aspx", response_class=HTMLResponse)
async def status_post(request: Request, session: SessionDep) -> HTMLResponse:
    form = await request.form()
    redis = request.app.state.redis
    ok = await captcha.check(
        redis, str(form.get("hd_captcha", "")), str(form.get("txtCaptcha", ""))
    )
    if not ok:
        return status_form(await captcha.issue(redis), "The letters you typed do not match.")
    row = await state.find(session, str(form.get("txtregno", "")))
    if row is None or row.site != "sspy":
        return status_form(await captcha.issue(redis), "No application found for this number.")
    line = await state.timeline(
        row, request.app.state.settings.portal_mock_step_seconds, now_of(request)
    )
    body = (
        f"<p>Registration number: <b>{escape(row.registration_no)}</b></p>{steps_html(line.steps)}"
    )
    return html.page("Application status", SITE, body)


@router.get("/oap/public_new/ApplicationStatus.ashx")
async def status_feed(request: Request, session: SessionDep, regno: str) -> JSONResponse:
    row = await state.find(session, regno)
    if row is None:
        return JSONResponse({"found": False}, status_code=404)
    line = await state.timeline(
        row, request.app.state.settings.portal_mock_step_seconds, now_of(request)
    )
    return JSONResponse({"found": True, **line.model_dump(mode="json")})


def mobile_form(token: str, message: str = "", error: str = "") -> HTMLResponse:
    shown = (f"<div class='err'>{escape(error)}</div>" if error else "") + (
        f"<div class='ok'>{escape(message)}</div>" if message else ""
    )
    schemes = [("OldAgePension", "Old age pension"), ("WidowPension", "Widow pension")]
    rows = (
        html.row("Scheme", html.select("ddl_schemetype", schemes))
        + html.row("Registration number", html.text("txtregno"))
        + html.row("Bank account number", html.text("txtaccount"))
        + html.row("New mobile number", html.text("mobno"))
        + html.row("OTP (demo OTP: 123456)", html.text("otp"))
        + html.captcha_row(PUBLIC, token, "txtCaptcha")
    )
    body = (
        f"{shown}<form method='post' action='{PUBLIC}/UserUpdateMobileNo.aspx'>{html.webforms_hidden()}"
        f"<table class='f'>{rows}</table><p><input class='btn' type='submit' name='btn_captcha' "
        "value='Update / बदलें'></p></form>"
    )
    return html.page("Update mobile number", SITE, body)


@router.get("/oap/public_new/UserUpdateMobileNo.aspx", response_class=HTMLResponse)
async def mobile_page(request: Request) -> HTMLResponse:
    return mobile_form(await captcha.issue(request.app.state.redis))


@router.post("/oap/public_new/UserUpdateMobileNo.aspx", response_class=HTMLResponse)
async def mobile_post(request: Request, session: SessionDep) -> HTMLResponse:
    form = await request.form()
    redis = request.app.state.redis
    settings = request.app.state.settings
    ok = await captcha.check(
        redis, str(form.get("hd_captcha", "")), str(form.get("txtCaptcha", ""))
    )
    if not ok:
        return mobile_form(await captcha.issue(redis), error="The letters do not match.")
    if str(form.get("otp", "")) != settings.mockgov_otp:
        return mobile_form(await captcha.issue(redis), error="The OTP is wrong.")
    row = await state.find(session, str(form.get("txtregno", "")))
    mobile = str(form.get("mobno", ""))
    if row is None or row.site != "sspy" or not (len(mobile) == 10 and mobile.isdigit()):
        return mobile_form(await captcha.issue(redis), error="Check the number and the mobile.")
    row.mobile = mobile
    await session.commit()
    return mobile_form(await captcha.issue(redis), message="Mobile number updated.")
