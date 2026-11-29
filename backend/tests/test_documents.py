import gzip

import pytest

from sahayak.documents.aadhaar_qr import QrError, read_secure_qr
from sahayak.documents.classify import classify
from sahayak.documents.fixtures import demo_record, demo_records
from sahayak.documents.offices import office_for
from sahayak.documents.records import DocRecord, DocType, Source
from tests.conftest import MakeClient, signup
from tests.test_forms import started


def qr_payload(*fields: str) -> str:
    body = b"\xff".join(f.encode() for f in fields) + b"\xff" + b"photo"
    return str(int.from_bytes(gzip.compress(body), "big"))


FIELDS = (
    "V2",
    "43211234567890123",
    "Kamla Devi",
    "01-01-1962",
    "F",
    "W/O Ram Prasad",
    "Barabanki",
    "Near school",
    "12",
    "Rampur",
    "226001",
    "Rampur PO",
    "Uttar Pradesh",
    "Main road",
    "Fatehpur",
    "Rampur",
)


def test_e_docs_08_a_secure_qr_is_read_without_any_key() -> None:
    record = read_secure_qr(qr_payload(*FIELDS))

    assert record.doc == DocType.aadhaar
    assert record.source == Source.qr
    assert record.name == "Kamla Devi"
    assert record.year_of_birth == 1962
    assert record.gender == "female"


def test_only_the_last_four_digits_of_the_aadhaar_are_kept() -> None:
    record = read_secure_qr(qr_payload(*FIELDS))

    assert record.last4 == "4321"
    assert "1234567890123" not in record.model_dump_json()


def test_a_code_that_is_not_a_secure_qr_is_refused() -> None:
    with pytest.raises(QrError):
        read_secure_qr("not a code")


def test_a_code_with_too_few_fields_is_refused() -> None:
    with pytest.raises(QrError):
        read_secure_qr(qr_payload("V2", "4321"))


def test_a_record_keeps_only_four_digits_whatever_it_is_given() -> None:
    record = DocRecord(doc=DocType.aadhaar, source=Source.typed, last4="2345 6789 0123")

    assert record.last4 == "0123"


def test_ocr_records_are_trusted_less_than_qr_records() -> None:
    qr = DocRecord(doc=DocType.aadhaar, source=Source.qr)
    ocr = DocRecord(doc=DocType.aadhaar, source=Source.ocr)

    assert ocr.trust < qr.trust


@pytest.mark.parametrize(
    ("text", "doc"),
    [
        ("Unique Identification Authority of India  आधार", DocType.aadhaar),
        ("State Bank of India Passbook IFSC SBIN0001234", DocType.bank_passbook),
        ("आय प्रमाण पत्र वार्षिक आय 36000", DocType.income_certificate),
        ("Ration Card अंत्योदय", DocType.ration_card),
        ("Death Certificate", DocType.death_certificate),
        ("a photo of a tree", DocType.unknown),
    ],
)
def test_e_docs_01_the_shown_document_is_recognised(text: str, doc: DocType) -> None:
    assert classify(text) == doc


def test_every_demo_record_is_labelled_demo() -> None:
    assert all(r.source == Source.demo for r in demo_records())


def test_a_demo_record_exists_for_the_core_documents() -> None:
    for doc in (DocType.aadhaar, DocType.bank_passbook, DocType.income_certificate):
        assert demo_record(doc) is not None


def test_each_document_says_where_to_get_it() -> None:
    assert office_for("income_certificate") is not None
    assert office_for("nothing") is None


async def test_e_docs_02_a_document_that_matches_what_we_know_is_ok(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents",
            json={"doc": "income_certificate", "demo": True},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    events = {e["type"]: e["payload"] for e in response.json()["events"]}
    assert response.status_code == 200
    assert events["docs.received"] == {"doc": "income_certificate", "source": "demo"}
    assert events["docs.checked"]["ok"] is True
    assert "docs.mismatch" not in events


async def test_e_check_05_a_different_income_on_the_document_is_a_mismatch(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents",
            json={"doc": "income_certificate", "text": "आय प्रमाण पत्र वार्षिक आय 90,000"},
            headers=headers,
        )
    finally:
        await ctx.__aexit__()

    events = response.json()["events"]
    checked = next(e["payload"] for e in events if e["type"] == "docs.checked")
    assert checked["ok"] is False
    assert checked["mismatched"] == ["annual_income"]
    assert any(e["type"] == "docs.mismatch" for e in events)


async def test_a_document_request_with_nothing_to_read_is_refused(
    make_client: MakeClient,
) -> None:
    ctx, client, headers, cid = await started(make_client)
    try:
        response = await client.post(
            f"/api/conversations/{cid}/documents", json={"doc": "aadhaar"}, headers=headers
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 422


async def test_another_users_conversation_does_not_take_documents(
    make_client: MakeClient,
) -> None:
    ctx, client, _, cid = await started(make_client)
    try:
        other = (await signup(client, email="other@example.com")).json()["access_token"]
        response = await client.post(
            f"/api/conversations/{cid}/documents",
            json={"doc": "aadhaar", "demo": True},
            headers={"Authorization": f"Bearer {other}"},
        )
    finally:
        await ctx.__aexit__()

    assert response.status_code == 404
