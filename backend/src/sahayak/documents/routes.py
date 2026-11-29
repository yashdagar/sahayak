from datetime import date

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from sahayak.agents.session import Stored
from sahayak.auth.routes import CurrentUser
from sahayak.dialog.events import Event
from sahayak.dialog.models import Conversation
from sahayak.dialog.routes import (
    ConversationCheckpoint,
    ConversationOut,
    EventOut,
    SessionDep,
    context_for,
    machine_of,
    owned_conversation,
    record_events,
    stored_state,
    summary,
)
from sahayak.documents.aadhaar_qr import QrError, read_secure_qr
from sahayak.documents.check import check_record
from sahayak.documents.fake_reader import read_demo
from sahayak.documents.fixtures import demo_record
from sahayak.documents.needs import KINDS
from sahayak.documents.ocr import parse_text
from sahayak.documents.records import DocRecord, DocType
from sahayak.forms.flow import FlowError

router = APIRouter(prefix="/api/conversations/{conversation_id}/documents", tags=["documents"])

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
PICTURES = (b"\x89PNG", b"\xff\xd8\xff", b"%PDF")


class DocumentIn(BaseModel):
    doc: str = Field(max_length=60)
    qr: str | None = Field(default=None, max_length=20_000)
    text: str | None = Field(default=None, max_length=20_000)
    demo: bool = False


class DocumentOut(BaseModel):
    conversation: ConversationOut
    events: list[EventOut]


def kind_of(doc: str) -> DocType:
    try:
        return DocType(doc)
    except ValueError:
        return KINDS.get(doc, DocType.other)


def record_of(
    body: DocumentIn, filename: str = "", known: dict[str, object] | None = None
) -> DocRecord:
    kind = kind_of(body.doc)
    if body.qr:
        try:
            return read_secure_qr(body.qr)
        except QrError as exc:
            raise FlowError(422, "That code could not be read.", "यह कोड पढ़ा नहीं जा सका।") from exc
    if body.text:
        return parse_text(body.text, kind)
    if body.demo:
        if known is not None:
            return read_demo(kind, filename, known)
        found = demo_record(kind)
        if found is not None:
            return found
    raise FlowError(
        422,
        "Send a code, the text of the document, a file, or ask for the demo one.",
        "कोड, दस्तावेज़ का लिखा हुआ रूप, फ़ाइल, या डेमो दस्तावेज़ भेजिए।",
    )


async def deliver(
    request: Request,
    session: SessionDep,
    conversation: Conversation,
    user_id: str,
    record: DocRecord,
    doc: str,
) -> DocumentOut:
    current: Stored = stored_state(conversation)
    if current.state == "docs.request":
        ctx = context_for(
            session,
            conversation,
            user_id,
            None,
            portal=request.app.state.portal,
            collect_documents=request.app.state.settings.collect_documents,
            memory_store=request.app.state.memory,
        )
        ctx.scratch["document"] = record
        checkpoint = ConversationCheckpoint(session, conversation)
        await checkpoint.save(await machine_of(request).run(current.state, ctx), ctx)
        return DocumentOut(conversation=summary(conversation), events=checkpoint.saved)
    found = check_record(record, current.session.confirmed, date.today())
    events = [
        Event(type="docs.received", payload={"doc": doc, "source": record.source.value}),
        Event(type="docs.checked", payload=found.model_dump()),
    ]
    for field in found.mismatched:
        events.append(Event(type="docs.mismatch", payload={"doc": doc, "field": field}))
    saved = await record_events(session, conversation, events)
    return DocumentOut(conversation=summary(conversation), events=saved)


@router.post("")
async def add_document(
    conversation_id: str,
    body: DocumentIn,
    request: Request,
    user: CurrentUser,
    session: SessionDep,
) -> DocumentOut:
    conversation = await owned_conversation(session, conversation_id, user.id, lock=True)
    known = stored_state(conversation).session.confirmed
    record = record_of(body, known=known)
    return await deliver(request, session, conversation, user.id, record, body.doc)


@router.post("/upload")
async def upload_document(
    conversation_id: str, request: Request, user: CurrentUser, session: SessionDep
) -> DocumentOut:
    form = await request.form()
    doc, file = str(form.get("doc", "")), form.get("file")
    if not doc or file is None or isinstance(file, str):
        raise FlowError(422, "Send the paper and which one it is.", "कागज़ और उसका नाम भेजिए।")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise FlowError(413, "That file is too large.", "यह फ़ाइल बहुत बड़ी है।")
    if not content.startswith(PICTURES):
        raise FlowError(415, "Send a photo or a PDF.", "फोटो या पीडीएफ़ भेजिए।")
    conversation = await owned_conversation(session, conversation_id, user.id, lock=True)
    known = stored_state(conversation).session.confirmed
    body = DocumentIn(doc=doc, demo=True)
    record = record_of(body, filename=file.filename or "", known=known)
    return await deliver(request, session, conversation, user.id, record, doc)
