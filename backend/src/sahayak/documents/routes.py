from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel, Field

from sahayak.auth.routes import CurrentUser
from sahayak.dialog.events import Event
from sahayak.dialog.routes import (
    ConversationOut,
    EventOut,
    SessionDep,
    owned_conversation,
    record_events,
    stored_state,
    summary,
)
from sahayak.documents.aadhaar_qr import QrError, read_secure_qr
from sahayak.documents.check import check_record
from sahayak.documents.fixtures import demo_record
from sahayak.documents.ocr import parse_text
from sahayak.documents.records import DocRecord, DocType
from sahayak.forms.flow import FlowError

router = APIRouter(prefix="/api/conversations/{conversation_id}/documents", tags=["documents"])


class DocumentIn(BaseModel):
    doc: DocType
    qr: str | None = Field(default=None, max_length=20_000)
    text: str | None = Field(default=None, max_length=20_000)
    demo: bool = False


class DocumentOut(BaseModel):
    conversation: ConversationOut
    events: list[EventOut]


def record_of(body: DocumentIn) -> DocRecord:
    if body.qr:
        try:
            return read_secure_qr(body.qr)
        except QrError as exc:
            raise FlowError(422, "That code could not be read.", "यह कोड पढ़ा नहीं जा सका।") from exc
    if body.text:
        return parse_text(body.text, body.doc)
    demo = demo_record(body.doc) if body.demo else None
    if demo is None:
        raise FlowError(
            422,
            "Send a code, the text of the document, or ask for the demo one.",
            "कोड, दस्तावेज़ का लिखा हुआ रूप, या डेमो दस्तावेज़ भेजिए।",
        )
    return demo


@router.post("")
async def add_document(
    conversation_id: str, body: DocumentIn, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    conversation = await owned_conversation(session, conversation_id, user.id, lock=True)
    record = record_of(body)
    known = stored_state(conversation).session.confirmed
    check = check_record(record, known, date.today())
    events = [
        Event(
            type="docs.received", payload={"doc": record.doc.value, "source": record.source.value}
        ),
        Event(type="docs.checked", payload=check.model_dump()),
    ]
    for field in check.mismatched:
        events.append(
            Event(type="docs.mismatch", payload={"doc": record.doc.value, "field": field})
        )
    saved = await record_events(session, conversation, events)
    return DocumentOut(conversation=summary(conversation), events=saved)
