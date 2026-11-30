from datetime import UTC, datetime, timedelta

import httpx

from sahayak.portal.adapter import Filed, Submission
from sahayak.portal.mock import MockPortal, reference_for
from tests.conftest import ClientContext, MakeClient, signup
from tests.test_forms import DETAILS, started

SENT = datetime(2026, 11, 29, 10, 0, tzinfo=UTC)


def filed(scheme_id: str = "up_widow_pension") -> Filed:
    return Filed(reference="SHY-261129-000001", scheme_id=scheme_id, submitted_at=SENT)


async def test_a_new_filing_has_only_the_first_step_done() -> None:
    timeline = await MockPortal(60).status(filed(), SENT)

    assert [s.key for s in timeline.steps if s.done] == ["submitted"]
    assert timeline.current == "submitted"
    assert timeline.simulated is True


async def test_the_timeline_moves_one_step_per_interval() -> None:
    portal = MockPortal(60)

    second = await portal.status(filed(), SENT + timedelta(seconds=61))
    last = await portal.status(filed(), SENT + timedelta(seconds=500))

    assert second.current == "block_verification"
    assert last.current == "first_payment"
    assert all(s.done and s.at for s in last.steps)


async def test_a_step_not_reached_has_no_time() -> None:
    timeline = await MockPortal(60).status(filed(), SENT + timedelta(seconds=30))

    assert [s.at for s in timeline.steps[1:]] == [None, None, None]


async def test_submitting_the_same_form_twice_gives_the_same_reference() -> None:
    portal = MockPortal()
    submission = Submission(scheme_id="up_widow_pension", form_hash="abc", values={})

    first = await portal.submit(submission, SENT)
    second = await portal.submit(submission, SENT)

    assert first.reference == second.reference == reference_for("abc", SENT)


async def test_a_different_form_gets_a_different_reference() -> None:
    portal = MockPortal()
    one = await portal.submit(Submission(scheme_id="s", form_hash="a", values={}), SENT)
    two = await portal.submit(Submission(scheme_id="s", form_hash="b", values={}), SENT)

    assert one.reference != two.reference


async def test_the_certificate_step_is_labelled_for_certificates() -> None:
    timeline = await MockPortal(60).status(filed("up_income_certificate"), SENT)

    assert timeline.steps[-1].label_en == "Certificate ready"


async def submitted_application(
    make_client: MakeClient,
) -> tuple[ClientContext, httpx.AsyncClient, dict[str, str], str]:
    ctx, client, headers, cid = await started(make_client, portal_mock_step_seconds=1)
    base = f"/api/conversations/{cid}/application"
    await client.post(base, json={"scheme_id": "up_widow_pension"}, headers=headers)
    await client.put(f"{base}/values", json={"values": DETAILS}, headers=headers)
    await client.post(f"{base}/consent", json={"agree": True}, headers=headers)
    application = (await client.get("/api/applications", headers=headers)).json()[0]["id"]
    return ctx, client, headers, application


async def test_status_lists_the_four_steps_for_the_owner(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    ctx.app.state.clock = lambda: datetime.now(UTC) + timedelta(seconds=10)
    try:
        response = await client.get(f"/api/applications/{application}/status", headers=headers)
    finally:
        await ctx.__aexit__()

    body = response.json()
    assert response.status_code == 200
    assert [s["key"] for s in body["steps"]] == [
        "submitted",
        "block_verification",
        "approved",
        "first_payment",
    ]
    assert body["current"] == "first_payment"
    assert body["document_ready"] is True
    assert body["certificate_ready"] is False


async def test_another_user_cannot_see_the_status(make_client: MakeClient) -> None:
    ctx, client, _, application = await submitted_application(make_client)
    try:
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        response = await client.get(
            f"/api/applications/{application}/status",
            headers={"Authorization": f"Bearer {other}"},
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404


async def test_the_acknowledgement_downloads_as_a_pdf_without_full_numbers(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.get(f"/api/applications/{application}/document", headers=headers)
    finally:
        await ctx.__aexit__()

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("attachment")
    assert response.content.startswith(b"%PDF")
    assert b"123456789012" not in response.content


async def test_the_acknowledgement_is_written_in_the_language_asked_for(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        english = await client.get(
            f"/api/applications/{application}/document", params={"lang": "en"}, headers=headers
        )
        hindi = await client.get(
            f"/api/applications/{application}/document", params={"lang": "hi"}, headers=headers
        )
        bad = await client.get(
            f"/api/applications/{application}/document", params={"lang": "fr"}, headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert english.content.startswith(b"%PDF") and hindi.content.startswith(b"%PDF")
    assert b"NotoSans-Regular" in english.content or b"NotoSans" in english.content
    assert b"NotoSansDevanagari" in hindi.content
    assert b"NotoSansDevanagari" not in english.content
    assert bad.status_code == 422


async def test_a_certificate_is_not_available_for_a_pension(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.get(
            f"/api/applications/{application}/document?kind=certificate", headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404
    assert response.json() == {"code": "not_available"}


async def test_status_of_an_application_not_yet_sent_is_a_conflict(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_widow_pension"},
            headers=headers,
        )
        application = (await client.get("/api/applications", headers=headers)).json()[0]["id"]
        response = await client.get(f"/api/applications/{application}/status", headers=headers)
    finally:
        await ctx.__aexit__()

    assert response.status_code == 409


async def test_a_clock_behind_the_submission_still_shows_it_submitted() -> None:
    timeline = await MockPortal(60).status(filed(), SENT - timedelta(minutes=5))

    assert timeline.current == "submitted"


async def test_the_printable_form_lists_what_is_filled_and_what_to_bring(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_widow_pension"},
            headers=headers,
        )
        response = await client.get(
            f"/api/conversations/{cid}/application/printable", headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


async def test_a_complaint_letter_names_the_application_and_the_issue(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "payment_not_received", "note": "Teen mahine ho gaye."},
            headers=headers,
        )
        reference = (await client.get("/api/applications", headers=headers)).json()[0]
    finally:
        await ctx.__aexit__()

    body = response.json()
    assert response.status_code == 200
    assert body["reference"].startswith("GRV-")
    assert body["simulated"] is True
    assert "Teen mahine ho gaye." in body["letter_en"]
    assert "पैसा नहीं मिला" in body["letter_hi"]
    assert reference["reference"] in body["letter_en"]


async def test_the_same_complaint_gets_the_same_reference(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    payload = {"category": "status_stuck", "note": ""}
    try:
        first = await client.post(
            f"/api/applications/{application}/grievance", json=payload, headers=headers
        )
        second = await client.post(
            f"/api/applications/{application}/grievance", json=payload, headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert first.json()["reference"] == second.json()["reference"]


async def test_another_user_cannot_draft_a_complaint(make_client: MakeClient) -> None:
    ctx, client, _, application = await submitted_application(make_client)
    try:
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "other"},
            headers={"Authorization": f"Bearer {other}"},
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404


async def test_a_complaint_needs_a_known_category(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "weather"},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 422


async def test_the_complaint_letter_downloads_as_a_pdf(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.post(
            f"/api/applications/{application}/grievance/letter",
            json={"category": "bribe_demanded", "note": "Pehle paise maange."},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


async def test_the_complaint_pdf_is_named_by_its_reference(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    payload = {"category": "wrong_details", "note": ""}
    try:
        letter = await client.post(
            f"/api/applications/{application}/grievance", json=payload, headers=headers
        )
        pdf = await client.post(
            f"/api/applications/{application}/grievance/letter", json=payload, headers=headers
        )
    finally:
        await ctx.__aexit__()

    reference = letter.json()["reference"]
    assert reference in pdf.headers["content-disposition"]


async def test_another_user_cannot_download_a_complaint_pdf(make_client: MakeClient) -> None:
    ctx, client, _, application = await submitted_application(make_client)
    try:
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        response = await client.post(
            f"/api/applications/{application}/grievance/letter",
            json={"category": "other"},
            headers={"Authorization": f"Bearer {other}"},
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404


async def test_a_complaint_about_an_unsent_application_is_a_conflict(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        await client.post(
            f"/api/conversations/{cid}/application",
            json={"scheme_id": "up_widow_pension"},
            headers=headers,
        )
        application = (await client.get("/api/applications", headers=headers)).json()[0]["id"]
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "other"},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 409


async def test_a_note_over_two_hundred_characters_is_refused(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "other", "note": "a" * 201},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 422


async def test_the_note_is_in_the_hindi_letter_too(make_client: MakeClient) -> None:
    ctx, client, headers, application = await submitted_application(make_client)
    try:
        response = await client.post(
            f"/api/applications/{application}/grievance",
            json={"category": "other", "note": "Teen mahine ho gaye."},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert "Teen mahine ho gaye." in response.json()["letter_hi"]
