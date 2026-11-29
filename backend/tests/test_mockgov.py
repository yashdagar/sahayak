import re
import uuid
from datetime import UTC, datetime, timedelta

import httpx

from sahayak.mockgov import captcha
from sahayak.mockgov.state import certificate_id
from tests.conftest import ClientContext, MakeClient

API = "/api/mockgov/apisetu.gov.in/edistrictup/v3"
SSPY = "/api/mockgov/sspy-up.gov.in/oap/public_new"
OLD_AGE = f"{SSPY}/UserRegistrationForm.aspx?Scheme=OldAgePension"
WIDOW = f"{SSPY}/UserRegistrationForm.aspx?Scheme=WidowPension"
EDIST = "/api/mockgov/edistrict.up.gov.in/edistrict/Certificate"
NFSA = "/api/mockgov/nfsa.up.gov.in/Food/TrackingRationCard"
KEYS = {"X-APISETU-CLIENTID": "demo-client", "X-APISETU-APIKEY": "demo-key"}


def body(**params: str) -> dict[str, object]:
    return {
        "txnId": str(uuid.uuid4()),
        "format": "pdf",
        "certificateParameters": {"ApplicationNo": "A", "CertificateID": "C", **params},
    }


async def solved(ctx: ClientContext, client: httpx.AsyncClient, page: str) -> tuple[str, str]:
    html = (await client.get(page)).text
    token = re.search(r'name="hd_captcha" value="([^"]+)"', html)
    assert token is not None
    answer = await captcha.answer_of(ctx.redis, token.group(1))
    assert answer is not None
    return token.group(1), answer


PERSON = {
    "txt_name": "Kamla Devi",
    "txt_fathers_name": "Ram Prasad",
    "txt_dob": "1962-01-01",
    "ddl_gender": "female",
    "ddl_Area": "rural",
    "ddl_category": "obc",
    "ddl_district": "Barabanki",
    "ddl_thesil": "Fatehpur",
    "txt_mobile": "9876543210",
    "txt_mobile_Confirm": "9876543210",
    "ddl_bank": "State Bank of India",
    "ddl_branch": "Fatehpur",
    "hidden_ifsc": "SBIN0001234",
    "txt_account_number": "123456789012",
    "txt_confirm_account_no": "123456789012",
}


async def test_the_api_without_partner_keys_is_unauthorized(client: httpx.AsyncClient) -> None:
    response = await client.post(f"{API}/incer/certificate", json=body())

    assert response.status_code == 401
    assert response.json() == {
        "error": "invalid_authentication",
        "errorDescription": "Authentication failed",
    }


async def test_a_request_with_a_bad_txn_id_is_a_400_in_the_published_shape(
    client: httpx.AsyncClient,
) -> None:
    payload = body()
    payload["txnId"] = "not-a-uuid"
    response = await client.post(f"{API}/incer/certificate", json=payload, headers=KEYS)

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_txnid"


async def test_a_request_without_the_numbers_is_a_missing_parameter(
    client: httpx.AsyncClient,
) -> None:
    payload = body()
    payload["certificateParameters"] = {}
    response = await client.post(f"{API}/incer/certificate", json=payload, headers=KEYS)

    assert response.json()["error"] == "missing_parameter"


async def test_only_pdf_is_a_valid_format(client: httpx.AsyncClient) -> None:
    payload = body()
    payload["format"] = "xml"
    response = await client.post(f"{API}/incer/certificate", json=payload, headers=KEYS)

    assert response.json()["error"] == "invalid_format"


async def test_the_demo_record_comes_back_as_a_pdf_for_every_certificate_type(
    client: httpx.AsyncClient,
) -> None:
    for code in ("incer", "ctcer", "dmcer", "btcer", "dtcer", "dpicr"):
        payload = body(ApplicationNo="DEMO-APP-1", CertificateID="DEMO-CERT-1")
        response = await client.post(f"{API}/{code}/certificate", json=payload, headers=KEYS)
        assert response.status_code == 200, code
        assert response.headers["content-type"] == "application/pdf"
        assert response.content.startswith(b"%PDF")


async def test_an_unknown_record_and_an_unknown_path_are_404s(client: httpx.AsyncClient) -> None:
    unknown = await client.post(f"{API}/incer/certificate", json=body(), headers=KEYS)
    path = await client.post(f"{API}/zzzzz/certificate", json=body(), headers=KEYS)

    assert unknown.json()["error"] == "record_not_found"
    assert path.json()["error"] == "url_not_found"


async def test_the_sspy_form_has_the_real_control_names_and_a_captcha(
    client: httpx.AsyncClient,
) -> None:
    page = (await client.get(OLD_AGE)).text

    for name in ("txt_name", "txt_fathers_name", "txt_dob", "txt_account_number", "txt_captcha"):
        assert f'name="{name}"' in page
    assert "__VIEWSTATE" in page and "Captcha.ashx?t=" in page


async def test_a_wrong_captcha_keeps_the_form_and_says_so(make_client: MakeClient) -> None:
    ctx = make_client()
    async with ctx as client:
        token, _ = await solved(ctx, client, OLD_AGE)
        response = await client.post(
            OLD_AGE,
            data={**PERSON, "hd_captcha": token, "txt_captcha": "WRONG"},
        )

    assert "do not match the picture" in response.text
    assert "lblRegNo" not in response.text


async def test_a_filled_sspy_form_gets_a_registration_number_and_a_status(
    make_client: MakeClient,
) -> None:
    ctx = make_client(portal_mock_step_seconds=1)
    async with ctx as client:
        token, answer = await solved(ctx, client, WIDOW)
        saved = await client.post(
            WIDOW,
            data={**PERSON, "hd_captcha": token, "txt_captcha": answer},
        )
        number = re.search(r"lblRegNo'>([^<]+)<", saved.text)
        assert number is not None
        feed = await client.get(f"{SSPY}/ApplicationStatus.ashx?regno={number.group(1)}")

    assert saved.status_code == 200
    assert "123456789012" not in saved.text
    assert feed.json()["steps"][0]["key"] == "submitted"
    assert feed.json()["reference"] == number.group(1)


async def test_a_posted_form_can_carry_the_number_the_caller_wants(make_client: MakeClient) -> None:
    ctx = make_client()
    async with ctx as client:
        for _ in range(2):
            token, answer = await solved(ctx, client, OLD_AGE)
            saved = await client.post(
                OLD_AGE,
                data={**PERSON, "hd_captcha": token, "txt_captcha": answer, "sahayak_ref": "SHY-1"},
            )
            assert "SHY-1" in saved.text


async def test_the_sspy_status_page_needs_the_captcha(make_client: MakeClient) -> None:
    ctx = make_client()
    async with ctx as client:
        token, answer = await solved(ctx, client, f"{SSPY}/ApplicationStatus.aspx")
        wrong = await client.post(
            f"{SSPY}/ApplicationStatus.aspx",
            data={"txtregno": "X", "hd_captcha": token, "txtCaptcha": "NOPE"},
        )
        token, answer = await solved(ctx, client, f"{SSPY}/ApplicationStatus.aspx")
        missing = await client.post(
            f"{SSPY}/ApplicationStatus.aspx",
            data={"txtregno": "X", "hd_captcha": token, "txtCaptcha": answer},
        )

    assert "do not match" in wrong.text
    assert "No application found" in missing.text


async def test_a_ration_card_is_tracked_with_a_captcha_and_an_otp(make_client: MakeClient) -> None:
    ctx = make_client()
    async with ctx as client:
        page = f"{NFSA}/TrackApplication.aspx"
        token, answer = await solved(ctx, client, page)
        sent = await client.post(
            page,
            data={
                "OTRNo": "UPRC2026000001",
                "mobileno": "9876543210",
                "hd_captcha": token,
                "txtCaptcha": answer,
                "btnOTP": "Send OTP",
            },
        )
        token, answer = await solved(ctx, client, page)
        found = await client.post(
            page,
            data={
                "OTRNo": "UPRC2026000001",
                "mobileno": "9876543210",
                "hd_captcha": token,
                "txtCaptcha": answer,
                "opt-value": "123456",
                "btnSearch": "Search",
            },
        )

    assert "ending 3210" in sent.text
    assert "UPRC2026000001" in found.text and "Ration card ready" in found.text


async def test_an_income_certificate_filed_on_edistrict_is_fetched_through_api_setu(
    make_client: MakeClient,
) -> None:
    ctx = make_client(portal_mock_step_seconds=1)
    async with ctx as client:
        token, answer = await solved(ctx, client, f"{EDIST}/IncomeCertificateApplication.aspx")
        filed = await client.post(
            f"{EDIST}/IncomeCertificateApplication.aspx",
            data={
                "full_name_en": "Kamla Devi",
                "father_name_en": "Ram Prasad",
                "mobile": "9876543210",
                "household_annual_income": "36000",
                "hd_captcha": token,
                "txt_captcha": answer,
            },
        )
        application = re.search(r"lblAppNo'>([^<]+)<", filed.text)
        assert application is not None
        number = application.group(1)
        request = body(ApplicationNo=number, CertificateID=certificate_id(number))
        early = await client.post(f"{API}/incer/certificate", json=request, headers=KEYS)
        ctx.app.state.clock = lambda: datetime.now(UTC) + timedelta(seconds=30)
        later = await client.post(f"{API}/incer/certificate", json=request, headers=KEYS)

    assert early.status_code == 404
    assert later.status_code == 200
    assert later.content.startswith(b"%PDF")
