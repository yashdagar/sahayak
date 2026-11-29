import re
from datetime import UTC, datetime

from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.flow.form import emit_all
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import office, short_name
from sahayak.agents.speech import cat, line, speak
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, has
from sahayak.agents.tools import Confirm, Say, SwitchIntent, Tool
from sahayak.forms.flow import FlowError, form_hash
from sahayak.portal.adapter import CaptchaRejected, PortalUnavailable, Submission
from sahayak.portal.mock import reference_for


def spoken_reference(reference: str) -> str:
    digits = "".join(ch for ch in reference if ch.isdigit())
    prefix = reference.split("-")[0]
    return " ".join([prefix, *(digits[i : i + 4] for i in range(0, len(digits), 4))])


class SubmitConsent(FlowState):
    name = "submit.consent"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    own_intents = frozenset({"repeat"})

    def state_card(self, ctx: TurnContext) -> str:
        return f"""You asked: "{ctx.session.last.hi}". This sends the form.
haan / bhej do -> confirm(answer="yes"). nahi / abhi nahi -> confirm(answer="no").
"Ek baar aur sunao", "phir se padho" -> switch_intent(intent="repeat").
Unclear -> say(purpose="clarify"). Never confirm(yes) unless they clearly said yes."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        self.say(ctx, "question", line(ctx, "submit.ask", name=short_name(app.scheme_id)))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        if isinstance(call, SwitchIntent) and call.intent == "repeat":
            s.review_group = 0
            return Transition.go("form.review", reason="read it again")
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        if call.answer == "no":
            s.return_to = self.name
            self.say(ctx, "paused", line(ctx, "submit.saved"), expects=Expects.open)
            return Transition.wait_for_user("paused", reason="not now")
        return await send(ctx, self.name)


async def send(ctx: TurnContext, current: str, answer: str | None = None) -> Transition:
    s = ctx.session
    pending = await ctx.applications.current()
    reference: str | None = None
    if ctx.portal is not None and pending is not None:
        now = datetime.now(UTC)
        digest = form_hash(pending)
        asked = s.captcha
        if asked is None:
            try:
                fresh = await ctx.portal.captcha(pending.scheme_id)
            except PortalUnavailable:
                return Transition.go("submit.fallback", reason="the portal is not reachable")
            if fresh is not None:
                s.captcha, s.captcha_tries = fresh.model_dump(), 0
                return Transition.go("submit.captcha", reason="the portal asks for the letters")
        filing = Submission(
            scheme_id=pending.scheme_id,
            form_hash=digest,
            values={k: str(v) for k, v in pending.values.items()},
            reference=reference_for(digest, now),
            captcha_token=asked["token"] if asked else None,
            captcha_answer=answer,
        )
        try:
            filed = await ctx.portal.submit(filing, now)
            reference = filed.reference
        except CaptchaRejected as rejected:
            s.captcha, s.captcha_tries = rejected.fresh.model_dump(), s.captcha_tries + 1
            ctx.scratch["prefix"] = line(ctx, "submit.captcha.wrong")
            if current == SubmitCaptcha.name:
                return await CAPTCHA.enter(ctx)
            return Transition.go(SubmitCaptcha.name, reason="the letters did not match")
        except PortalUnavailable:
            return Transition.go("submit.fallback", reason="the portal is not reachable")
    try:
        state, events = await ctx.applications.submit("relative" if s.other else "self", reference)
    except FlowError:
        ctx.scratch["prefix"] = line(ctx, "submit.incomplete")
        return Transition.go("form.ask", reason="the form is not complete")
    await emit_all(ctx, events)
    s.reference, s.captcha = state.reference, None
    await remember_filing(ctx, state.scheme_id)
    for task in s.tasks:
        if task.scheme_id == state.scheme_id:
            task.status = "done"
    s.clear_form()
    speak(ctx, current, "result", receipt(ctx, state.scheme_id), Expects.open.value)
    return Transition.wait_for_user("submit.done", reason="submitted")


def receipt(ctx: TurnContext, scheme_id: str) -> Line:
    s = ctx.session
    done = line(
        ctx, "submit.done", ref=spoken_reference(s.reference or ""), office=office(scheme_id)
    )
    nxt = f"submit.next.{scheme_id}" if has(f"submit.next.{scheme_id}") else "submit.next"
    waiting = [
        line(
            ctx,
            "submit.waiting",
            name=short_name(t.scheme_id),
            doc=short_name(scheme_id),
        )
        for t in s.tasks
        if t.status == "waiting" and t.waiting_for == scheme_id
    ]
    return cat(done, line(ctx, nxt), *waiting)


class SubmitDone(FlowState):
    name = "submit.done"
    allowed_tools = (SwitchIntent, Say)
    own_intents = frozenset({"repeat"})

    def state_card(self, ctx: TurnContext) -> str:
        return """The form was sent and you read the application number.
"Number phir se bolo", "dobara batao" -> switch_intent(intent="repeat").
Anything else (thank you, bas, theek hai) -> say(purpose="clarify")."""

    async def enter(self, ctx: TurnContext) -> Transition:
        ref = spoken_reference(ctx.session.reference or "")
        self.say(ctx, "result", line(ctx, "submit.number", ref=ref), expects=Expects.open)
        return Transition.stay()

    async def on_say(self, call: Say, ctx: TurnContext) -> Transition:
        return self.finish(ctx)

    def finish(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "result", line(ctx, "end"), expects=Expects.open)
        return Transition.wait_for_user("done", reason="finished")

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, SwitchIntent) and call.intent == "repeat":
            return await self.enter(ctx)
        return self.finish(ctx)


class SubmitFallback(FlowState):
    name = "submit.fallback"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    own_intents = frozenset({"repeat"})

    def state_card(self, ctx: TurnContext) -> str:
        return """The portal could not be reached. You told them about a printed form and asked
whether to try again.
haan / dobara koshish karo -> confirm(answer="yes"). nahi / baad mein -> confirm(answer="no").
Unclear -> say(purpose="clarify")."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        app = await ctx.applications.current()
        scheme = app.scheme_id if app else ""
        ctx.emit(
            "form.fallback",
            reason_en="The portal could not be reached.",
            reason_hi="पोर्टल अभी नहीं खुल रहा।",
            printable_url=f"/api/conversations/{ctx.conversation_id}/application/printable",
        )
        self.say(
            ctx,
            "question",
            line(ctx, "submit.fallback", name=short_name(scheme), office=office(scheme)),
        )
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, Confirm) and call.answer == "yes":
            return Transition.go("submit.consent", reason="try again")
        if isinstance(call, Confirm):
            ctx.session.return_to = self.name
            self.say(ctx, "paused", line(ctx, "submit.saved"), expects=Expects.open)
            return Transition.wait_for_user("paused", reason="not now")
        return await self.enter(ctx)


async def remember_filing(ctx: TurnContext, scheme_id: str) -> None:
    store = ctx.memory_store
    if store is None:
        return
    area = ctx.session.confirmed.get("area_type")
    text = f"Applied for {scheme_id} on {datetime.now(UTC):%Y-%m-%d}."
    if area:
        text += f" Lives in a {area} area."
    await store.remember(
        ctx.user_id, text, {"kind": "applied", "scheme_id": scheme_id, "area": area or ""}
    )


CAPTCHA_CODE = re.compile(r"^[A-Za-z0-9]{4,8}$")


class SubmitCaptcha(FlowState):
    name = "submit.captcha"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.open
    own_intents = frozenset({"repeat"})

    def state_card(self, ctx: TurnContext) -> str:
        return """The portal showed a picture of letters. The person types them; the letters
are read by code, never by you. "Nahi", "baad mein" -> confirm(answer="no").
Anything else -> say(purpose="clarify")."""

    def read_by_code(self, ctx: TurnContext) -> str | None:
        typed = "".join((ctx.user_text or "").split())
        shown = ctx.session.captcha
        if shown is None or not CAPTCHA_CODE.match(typed) or len(typed) != shown["length"]:
            return None
        ctx.scratch["captcha"] = typed.upper()
        ctx.user_text = "[letters]"
        return "captcha"

    async def without_call(self, ctx: TurnContext) -> Transition:
        typed = ctx.scratch.pop("captcha", None)
        if typed is not None and ctx.session.captcha is not None:
            return await send(ctx, self.name, typed)
        return await self.enter(ctx)

    async def enter(self, ctx: TurnContext) -> Transition:
        shown = ctx.session.captcha
        if shown is None:
            return Transition.go("submit.consent", reason="no letters to type")
        said = cat(ctx.scratch.pop("prefix", None), line(ctx, "submit.captcha"))
        self.say(
            ctx,
            "question",
            said,
            expects=Expects.open,
            input={
                "captcha": True,
                "image_url": shown["image_url"],
                "length": shown["length"],
                "label_hi": "तस्वीर के अक्षर",
                "label_en": "Letters in the picture",
            },
        )
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, Confirm) and call.answer == "no":
            ctx.session.return_to = "submit.consent"
            ctx.session.captcha = None
            self.say(ctx, "paused", line(ctx, "submit.saved"), expects=Expects.open)
            return Transition.wait_for_user("paused", reason="not now")
        return await self.enter(ctx)


CAPTCHA = SubmitCaptcha()
STATES = (SubmitConsent(), SubmitDone(), SubmitFallback(), CAPTCHA)
