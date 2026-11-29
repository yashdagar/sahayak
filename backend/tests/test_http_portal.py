import httpx

from sahayak.mockgov import captcha
from sahayak.portal.adapter import CaptchaRejected, Filed, Submission
from sahayak.portal.http import HttpPortal
from tests.conftest import MakeClient

VALUES = {
    "full_name_en": "Kamla Devi",
    "father_name_en": "Ramlal",
    "gender": "female",
    "date_of_birth": "1962-01-01",
    "area_type": "rural",
    "social_category": "obc",
    "district": "Barabanki",
    "tehsil": "Fatehpur",
    "mobile": "9876543210",
    "bank_name": "State Bank of India",
    "bank_branch": "Fatehpur",
    "ifsc": "SBIN0001234",
    "bank_account_number": "123456789012",
}


async def test_the_http_portal_files_a_pension_by_posting_the_portals_own_form(
    make_client: MakeClient,
) -> None:
    ctx = make_client(portal_mode="mockgov", portal_mock_step_seconds=1)
    async with ctx:
        portal = ctx.app.state.portal
        assert isinstance(portal, HttpPortal)
        shown = await portal.captcha("up_old_age_pension")
        assert shown is not None
        answer = await captcha.answer_of(ctx.redis, shown.token)
        assert answer is not None
        sent = Submission(
            scheme_id="up_old_age_pension",
            form_hash="h1",
            values=VALUES,
            reference="SHY-261130-111111",
            captcha_token=shown.token,
            captcha_answer=answer,
        )
        from datetime import UTC, datetime

        now = datetime.now(UTC)
        receipt = await portal.submit(sent, now)
        line = await portal.status(
            Filed(reference=receipt.reference, scheme_id="up_old_age_pension", submitted_at=now),
            now,
        )

    assert receipt.reference == "SHY-261130-111111"
    assert line.steps[0].key == "submitted"


async def test_a_wrong_captcha_raises_with_a_fresh_picture(make_client: MakeClient) -> None:
    ctx = make_client(portal_mode="mockgov")
    async with ctx:
        portal = ctx.app.state.portal
        shown = await portal.captcha("up_widow_pension")
        assert shown is not None
        from datetime import UTC, datetime

        try:
            await portal.submit(
                Submission(
                    scheme_id="up_widow_pension",
                    form_hash="h2",
                    values=VALUES,
                    captcha_token=shown.token,
                    captcha_answer="WRONG",
                ),
                datetime.now(UTC),
            )
        except CaptchaRejected as rejected:
            assert rejected.fresh.token != shown.token
        else:
            raise AssertionError("the letters should not have matched")


async def test_the_captcha_picture_is_served_as_a_png(make_client: MakeClient) -> None:
    ctx = make_client(portal_mode="mockgov")
    async with ctx as client:
        shown = await ctx.app.state.portal.captcha("up_old_age_pension")
        assert shown is not None
        image = await client.get(shown.image_url)

    assert isinstance(client, httpx.AsyncClient)
    assert image.headers["content-type"] == "image/png"
    assert image.content.startswith(b"\x89PNG")


async def test_the_default_portal_is_the_plain_mock(make_client: MakeClient) -> None:
    ctx = make_client()
    async with ctx:
        assert not isinstance(ctx.app.state.portal, HttpPortal)
