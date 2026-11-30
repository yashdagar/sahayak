import httpx

from sahayak.agents.session import Stored
from sahayak.dialog.models import Conversation
from sahayak.documents.fake_reader import read_demo
from sahayak.documents.needs import needs_for
from sahayak.documents.records import DocType
from tests.conftest import ClientContext, MakeClient
from tests.flow import NO, YES, Talk
from tests.form_talk import asked
from tests.scheme_talk import AAP_BATAO, OLD_AGE, at_choice
from tests.scripted import tool_call
from tests.test_forms import started


async def at_papers() -> Talk:
    t = await at_choice()
    t.collect_documents = True
    await t.talk(AAP_BATAO, YES)
    await t.turn(YES)
    assert t.state == "docs.request"
    return t


def known(t: Talk) -> dict[str, object]:
    return dict(t.session.confirmed) | {"full_name_en": "Kamla Devi"}


async def give(t: Talk, filename: str = "scan.jpg") -> None:
    need = t.session.docs_left[0]
    kind = {
        "aadhaar_copy": DocType.aadhaar,
        "bank_passbook_first_page": DocType.bank_passbook,
        "income_certificate": DocType.income_certificate,
        "applicant_photo": DocType.photo,
        "age_certificate": DocType.age_certificate,
        "no_other_pension_affidavit": DocType.affidavit,
    }[need]
    await t.upload(read_demo(kind, filename, known(t)))


def test_a_pension_asks_for_every_paper_the_portal_wants_uploaded() -> None:
    keys = [n.key for n in needs_for(OLD_AGE)]

    assert keys == [
        "aadhaar_copy",
        "bank_passbook_first_page",
        "age_certificate",
        "income_certificate",
        "applicant_photo",
        "no_other_pension_affidavit",
    ]


async def test_the_papers_come_before_the_form_and_each_is_asked_with_a_picker() -> None:
    t = await at_papers()

    said = t.last()
    assert said["expects"] == "document"
    assert said["input"]["doc"] == "aadhaar_copy"
    assert said["input"]["outline"] == "card"
    assert said["input"]["sample"] is True
    assert not t.applications.started


async def test_each_upload_is_received_checked_and_the_next_paper_is_asked() -> None:
    t = await at_papers()
    await give(t)

    assert t.of_type("docs.received")[-1].payload["doc"] == "aadhaar_copy"
    assert t.of_type("docs.checked")[-1].payload["ok"] is True
    assert t.last()["input"]["doc"] == "bank_passbook_first_page"
    assert "Got it" in t.last()["en"]


async def test_every_paper_uploaded_opens_the_form_with_the_ifsc_from_the_passbook() -> None:
    t = await at_papers()
    for _ in range(6):
        await give(t)

    assert t.state == "form.ask"
    assert t.applications.started == [OLD_AGE]
    assert asked(t) != "ifsc"
    assert t.applications.states[-1].values["ifsc"] == "SBIN0001234"


async def test_e_docs_05_a_paper_that_differs_asks_which_is_right() -> None:
    t = await at_papers()
    await give(t, "wrong-scan.jpg")

    assert t.state == "docs.mismatch"
    assert t.of_type("docs.mismatch")[-1].payload == {"doc": "aadhaar_copy", "field": "name"}
    assert t.last()["expects"] == "yes_no"


async def test_keeping_what_was_said_moves_on_and_no_asks_for_the_right_paper() -> None:
    kept = await at_papers()
    await give(kept, "wrong-scan.jpg")
    await kept.turn(YES)
    again = await at_papers()
    await give(again, "wrong-scan.jpg")
    await again.turn(NO)

    assert (
        kept.state == "docs.request" and kept.last()["input"]["doc"] == "bank_passbook_first_page"
    )
    assert again.state == "docs.request" and again.last()["input"]["doc"] == "aadhaar_copy"


async def test_a_paper_the_person_does_not_have_can_come_later() -> None:
    t = await at_papers()
    await t.turn(tool_call("doc_status", kind="aadhaar_copy", status="later"), text="abhi nahi hai")

    assert t.session.docs_skipped == ["aadhaar_copy"]
    assert t.last()["input"]["doc"] == "bank_passbook_first_page"
    assert "later" in t.last()["en"]


async def test_without_the_setting_the_form_opens_with_no_papers_asked() -> None:
    t = await at_choice()
    await t.talk(AAP_BATAO, YES)
    await t.turn(YES)

    assert t.state == "form.ask"


PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


async def at_papers_over_the_api(
    make_client: MakeClient,
) -> tuple[ClientContext, httpx.AsyncClient, dict[str, str], str]:
    ctx, client, headers, cid = await started(make_client, collect_documents=True)
    async with ctx.app.state.db.sessions() as session:
        row = await session.get(Conversation, cid)
        assert row is not None
        stored = Stored.load(row.state)
        stored.state = "docs.request"
        stored.session.docs_for = OLD_AGE
        stored.session.docs_left = [n.key for n in needs_for(OLD_AGE)]
        row.state = stored.model_dump(mode="json")
        await session.commit()
    return ctx, client, headers, cid


async def test_an_uploaded_photo_is_read_and_the_next_paper_is_asked(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await at_papers_over_the_api(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents/upload",
            data={"doc": "aadhaar_copy"},
            files={"file": ("aadhaar.png", PNG, "image/png")},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    events = response.json()["events"]
    types = [e["type"] for e in events]
    spoken = [e["payload"] for e in events if e["type"] == "agent.speaking"][-1]
    assert response.status_code == 200
    assert "docs.received" in types and "docs.checked" in types
    assert spoken["input"]["doc"] == "bank_passbook_first_page"
    assert response.json()["conversation"]["state"] == "docs.request"


async def test_a_file_that_is_not_a_photo_or_pdf_is_refused(make_client: MakeClient) -> None:
    ctx, client, headers, cid = await at_papers_over_the_api(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents/upload",
            data={"doc": "aadhaar_copy"},
            files={"file": ("notes.txt", b"hello", "text/plain")},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 415


async def test_the_sample_button_sends_the_paper_name_and_is_accepted(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await at_papers_over_the_api(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents",
            json={"doc": "aadhaar_copy", "demo": True},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 200
    assert response.json()["conversation"]["state"] == "docs.request"
