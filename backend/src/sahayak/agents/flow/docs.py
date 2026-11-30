from datetime import date

from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.pipeline import Expects
from sahayak.agents.speech import add_prefix, cat, line
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, pair
from sahayak.agents.tools import Confirm, DocStatus, Say, SwitchIntent, Tool
from sahayak.documents.check import check_record
from sahayak.documents.needs import DocNeed, needs_for
from sahayak.documents.records import DocRecord, DocType

FIELDS: dict[str, Line] = {
    "name": ("नाम", "name"),
    "age": ("उम्र", "age"),
    "annual_income": ("आय", "income"),
}
FROM_PASSBOOK = ("ifsc", "bank_name")


def start_collecting(ctx: TurnContext, scheme_id: str) -> bool:
    """Lines up the papers this form needs, once per scheme. True while any is still to come."""
    s = ctx.session
    if s.docs_for != scheme_id:
        s.docs_for = scheme_id
        s.docs_left = [n.key for n in needs_for(scheme_id)]
        s.docs_skipped, s.doc_facts = [], {}
    return bool(s.docs_left)


def current_need(ctx: TurnContext) -> DocNeed | None:
    s = ctx.session
    if not s.docs_left or s.docs_for is None:
        return None
    return next((n for n in needs_for(s.docs_for) if n.key == s.docs_left[0]), None)


def label_of(need: DocNeed) -> Line:
    return need.label_hi, need.label_en


class DocsRequest(FlowState):
    name = "docs.request"
    allowed_tools = (DocStatus, Confirm, SwitchIntent, Say)
    expects = Expects.document

    def state_card(self, ctx: TurnContext) -> str:
        need = current_need(ctx)
        asked = need.label_en if need else "a paper"
        return f"""You asked the user to upload: {asked}. They use the camera or pick a file on
the screen; you never see the file. If they say they do not have it now ("abhi nahi hai",
"kho gaya") -> doc_status(kind="{need.key if need else ""}", status="later" or "lost").
Anything unclear -> say(purpose="clarify")."""

    def question_line(self, ctx: TurnContext) -> Line:
        need = current_need(ctx)
        return line(ctx, "docs.ask", doc=label_of(need)) if need else ("", "")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "docs.fallback"), Expects.document

    async def enter(self, ctx: TurnContext) -> Transition:
        need = current_need(ctx)
        if need is None:
            return Transition.go("form.start", reason="every paper is in")
        said = cat(ctx.scratch.pop("prefix", None), self.question_line(ctx))
        self.say(
            ctx,
            "question",
            said,
            expects=Expects.document,
            input={
                "doc": need.key,
                "kind": need.kind.value,
                "label_hi": need.label_hi,
                "label_en": need.label_en,
                "outline": need.outline,
                "sample": True,
            },
        )
        return Transition.stay()

    async def without_call(self, ctx: TurnContext) -> Transition:
        record = ctx.scratch.pop("document", None)
        if isinstance(record, DocRecord):
            return await self.received(ctx, record)
        return await self.enter(ctx)

    async def received(self, ctx: TurnContext, record: DocRecord) -> Transition:
        s = ctx.session
        need = current_need(ctx)
        if need is None:
            return Transition.go("form.start", reason="every paper is in")
        ctx.emit("docs.received", doc=need.key, kind=record.doc.value, source=record.source.value)
        person = s.subject
        known = dict(s.confirmed)
        if person is not None:
            known |= {"full_name_en": person.name_en, "full_name_hi": person.name_hi}
        found = check_record(record, known, date.today())
        ctx.emit("docs.checked", doc=need.key, **found.model_dump(exclude={"doc"}))
        if found.mismatched:
            for field in found.mismatched:
                ctx.emit("docs.mismatch", doc=need.key, field=field)
            s.doc_mismatch = {"doc": need.key, "field": found.mismatched[0]}
            return Transition.go("docs.mismatch", reason="the paper differs")
        return await self.accept(ctx, record, need)

    async def accept(self, ctx: TurnContext, record: DocRecord | None, need: DocNeed) -> Transition:
        s = ctx.session
        s.docs_left = [k for k in s.docs_left if k != need.key]
        if record is not None and record.doc == DocType.bank_passbook:
            read = {"ifsc": record.ifsc}
            s.doc_facts.update({k: v for k, v in read.items() if v and k not in s.confirmed})
        add_prefix(ctx, line(ctx, "docs.got"))
        if s.docs_left:
            return await self.enter(ctx)
        return Transition.go("form.start", reason="every paper is in")

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        need = current_need(ctx)
        if isinstance(call, DocStatus) and need is not None:
            s = ctx.session
            s.docs_skipped.append(need.key)
            s.docs_left = [k for k in s.docs_left if k != need.key]
            add_prefix(ctx, line(ctx, "docs.later"))
            if s.docs_left:
                return await self.enter(ctx)
            return Transition.go("form.start", reason="the rest can wait")
        return await self.enter(ctx)


class DocsMismatch(FlowState):
    name = "docs.mismatch"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        return """You told the user their paper shows something different from what they said, and
asked whether what they told you is right.
haan / sahi hai -> confirm(answer="yes"). nahi / galat -> confirm(answer="no")."""

    def question_line(self, ctx: TurnContext) -> Line:
        mismatch = ctx.session.doc_mismatch or {}
        need = current_need(ctx)
        field = FIELDS.get(str(mismatch.get("field")), ("जानकारी", "detail"))
        return line(ctx, "docs.mismatch", doc=label_of(need) if need else ("", ""), field=field)

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "question", self.question_line(ctx), expects=Expects.yes_no)
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        need = current_need(ctx)
        if not isinstance(call, Confirm) or need is None:
            return await self.enter(ctx)
        s.doc_mismatch = None
        if call.answer == "yes":
            s.docs_left = [k for k in s.docs_left if k != need.key]
            add_prefix(ctx, line(ctx, "docs.kept"))
            if s.docs_left:
                return Transition.go("docs.request", reason="kept what they said")
            return Transition.go("form.start", reason="every paper is in")
        add_prefix(ctx, line(ctx, "docs.again"))
        return Transition.go("docs.request", reason="upload the right paper")


STATES = (DocsRequest(), DocsMismatch())
