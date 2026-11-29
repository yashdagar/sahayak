import logging
from typing import Any, ClassVar

from sahayak.agents.affirm import bare_yes, said_yes
from sahayak.agents.context import TurnContext
from sahayak.agents.facts import key_problems, spoken_facts
from sahayak.agents.guards import say_en_guard, say_guard
from sahayak.agents.pipeline import Expects, PromptView, ToolState
from sahayak.agents.session import Spoken
from sahayak.agents.speech import cat, line, profile_changed, speak
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line
from sahayak.agents.tools import (
    AnswerAboutScheme,
    Confirm,
    PickPerson,
    RecordFacts,
    Say,
    SwitchIntent,
    Tool,
)

logger = logging.getLogger("sahayak.agents")

ANSWER_TOOLS = (RecordFacts, Confirm, PickPerson, SwitchIntent)
GLOBAL_INTENTS = frozenset(
    {
        "pause",
        "help",
        "cancel",
        "delete_data",
        "repeat",
        "resume",
        "identity",
        "undo",
        "switch_person",
    }
)
OVERLAYS = {
    "pause": "paused",
    "help": "help",
    "cancel": "cancel.confirm",
    "delete_data": "delete.confirm",
}


class FlowState(ToolState):
    overlay: ClassVar[bool] = False
    own_intents: ClassVar[frozenset[str]] = frozenset()
    reserved_keys: ClassVar[frozenset[str]] = frozenset()
    model_may_clarify: ClassVar[bool] = True

    def answer_tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        return tuple(t for t in self.tools(ctx) if t in ANSWER_TOOLS)

    def goal(self, ctx: TurnContext) -> str:
        return f'the answer to "{ctx.session.last.en or ctx.session.last.hi}"'

    async def without_call(self, ctx: TurnContext) -> Transition:
        return await self.enter(ctx)

    async def typed(self, ctx: TurnContext, value: Any) -> Transition:
        return await self.enter(ctx)

    async def enter(self, ctx: TurnContext) -> Transition:
        last = ctx.session.last
        self.say(ctx, "question", (last.hi, last.en), field=last.field)
        return Transition.stay()

    async def goto(self, ctx: TurnContext, name: str, reason: str = "") -> Transition:
        if name == self.name:
            return await self.enter(ctx)
        return Transition.go(name, reason=reason)

    async def handle(self, ctx: TurnContext) -> Transition:
        changed = ctx.scratch.pop("change", None)
        if changed:
            return await self.change(ctx, str(changed))
        if "typed" in ctx.scratch:
            return await self.typed(ctx, ctx.scratch.pop("typed"))
        call = ctx.tool_call
        if call is not None and type(call) in self.tools(ctx):
            ctx.tool_call = None
            if self.infers_yes(call, ctx):
                fields = {"state": self.name, "reason": "bare yes", "tool": call.name}
                if isinstance(call, Say):
                    fields["purpose"] = call.purpose
                ctx.emit("confirm.inferred", **fields)
                logger.info("confirm.inferred", extra={"fields": fields})
                call = Confirm(tool="confirm", answer="yes")
            handled = await self.intercept(call, ctx)
            if handled is not None:
                return handled
            if self.refuses(call, ctx):
                ctx.emit("confirm.refused", state=self.name)
                assert isinstance(call, Confirm)
                return await self.refused(call, ctx)
            misses = ctx.session.misses
            transition = await self.apply(call, ctx)
            if ctx.session.misses == misses:
                ctx.session.misses = 0
            return transition
        return await super().handle(ctx)

    def is_readback(self, ctx: TurnContext) -> bool:
        return False

    def infers_yes(self, call: Tool, ctx: TurnContext) -> bool:
        waiting = self.is_readback(ctx) or (
            Confirm in self.tools(ctx) and self.expecting(ctx) == Expects.yes_no
        )
        heard = isinstance(call, RecordFacts) or (
            isinstance(call, Say) and call.purpose in ("clarify", "redirect")
        )
        return waiting and heard and bare_yes(ctx.user_text)

    def refuses(self, call: Tool, ctx: TurnContext) -> bool:
        spoken = ctx.user_text
        return (
            isinstance(call, Confirm)
            and call.answer == "yes"
            and spoken is not None
            and not said_yes(spoken)
            and not ctx.scratch.get("affirmed")
        )

    def yes_no_line(self, ctx: TurnContext) -> Line:
        return cat(line(ctx, "yes_no.reask"), self.question_line(ctx))

    async def refused(self, call: Confirm, ctx: TurnContext) -> Transition:
        ctx.session.misses += 1
        self.say(
            ctx,
            "clarify",
            self.yes_no_line(ctx),
            expects=Expects.yes_no,
            field=self.question(ctx).field,
        )
        return Transition.stay("not a clear yes")

    def say(
        self,
        ctx: TurnContext,
        kind: str,
        said: Line,
        *,
        expects: Expects | None = None,
        field: str | None = None,
        **extra: object,
    ) -> None:
        shown = (expects or self.expecting(ctx)).value
        speak(ctx, self.name, kind, said, shown, field=field, **extra)

    def question(self, ctx: TurnContext) -> Spoken:
        return ctx.session.last

    def question_line(self, ctx: TurnContext) -> Line:
        last = self.question(ctx)
        return last.hi, last.en

    def example(self, ctx: TurnContext) -> Line | None:
        return None

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.open"), Expects.open

    def clarify_line(self, ctx: TurnContext) -> Line:
        return cat(line(ctx, "sorry"), self.question_line(ctx))

    async def miss(self, ctx: TurnContext, said: Line | None) -> Transition:
        s = ctx.session
        s.misses += 1
        field = self.question(ctx).field
        if s.misses >= 3:
            fallback, expects = self.fallback(ctx)
            self.say(
                ctx,
                "clarify",
                cat(fallback, line(ctx, "miss.family_help")),
                expects=expects,
                field=field,
            )
            return Transition.stay("fallback")
        said = said or self.clarify_line(ctx)
        if s.misses == 2:
            said = cat(said, self.example(ctx))
        self.say(ctx, "clarify", said, field=field)
        return Transition.stay("miss")

    async def not_understood(self, ctx: TurnContext) -> None:
        await self.miss(ctx, None)

    async def reask(self, ctx: TurnContext, reason: str) -> None:
        await self.miss(ctx, line(ctx, "reask.silence"))

    async def greet(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "clarify", cat(line(ctx, "greet.back"), self.question_line(ctx)))
        return Transition.stay("greeted")

    def prompt_view(self, ctx: TurnContext) -> PromptView:
        person = ctx.session.subject
        if person is None:
            return PromptView(subject_name="not chosen yet", relation="unknown", facts={})
        return PromptView(
            subject_name=person.name_en or person.name_hi,
            relation=person.relation,
            facts=spoken_facts(ctx.session.confirmed),
        )

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if isinstance(call, RecordFacts):
            return key_problems(list(call.facts), reserved=self.reserved_keys)
        if isinstance(call, Confirm):
            empty = [k for k, v in call.corrections.items() if v == ""]
            if empty and not self.may_reask(empty, ctx):
                return [f"corrections.{k}: give the corrected value." for k in empty]
            return key_problems(list(call.corrections))
        return []

    def may_reask(self, keys: list[str], ctx: TurnContext) -> bool:
        return False

    async def intercept(self, call: Tool, ctx: TurnContext) -> Transition | None:
        s = ctx.session
        if isinstance(call, Say):
            return await self.on_say(call, ctx)
        if isinstance(call, AnswerAboutScheme):
            return await self.answer(call, ctx)
        if not isinstance(call, SwitchIntent) or call.intent in self.own_intents:
            return None
        if call.intent not in GLOBAL_INTENTS:
            return None
        s.misses = 0
        match call.intent:
            case "pause" | "help" | "cancel" | "delete_data":
                if not self.overlay:
                    s.return_to = self.name
                return Transition.go(OVERLAYS[call.intent], reason=call.intent)
            case "repeat" | "resume":
                last = s.last
                self.say(ctx, last.kind, (last.hi, last.en), field=last.field)
                return Transition.stay("repeated")
            case "identity":
                self.say(ctx, "clarify", cat(line(ctx, "identity"), self.question_line(ctx)))
                return Transition.stay("identity")
            case "undo":
                return await self.undo(ctx)
            case _:
                return Transition.go("subject.switch_requested", reason="switch person")

    async def on_say(self, call: Say, ctx: TurnContext) -> Transition:
        match call.purpose:
            case "greet":
                return await self.greet(ctx)
            case "reassure":
                self.say(ctx, "clarify", cat(line(ctx, "reassure"), self.question_line(ctx)))
                return Transition.stay("reassured")
            case "refuse":
                ctx.emit("policy.refused", state=self.name)
                self.say(
                    ctx,
                    "clarify",
                    cat(line(ctx, "pressure"), self.question_line(ctx)),
                    field=self.question(ctx).field,
                )
                return Transition.stay("refused")
            case "redirect":
                return await self.miss(ctx, cat(line(ctx, "off_topic"), self.question_line(ctx)))
        problems = say_guard(call.text_hi, ctx.user_text) + say_en_guard(call.text_en)
        if problems:
            ctx.emit("guard.rejected", state=self.name, problems=problems)
        if problems or not self.model_may_clarify or call.text_en is None:
            return await self.miss(ctx, None)
        return await self.miss(ctx, (call.text_hi, call.text_en))

    async def answer(self, call: AnswerAboutScheme, ctx: TurnContext) -> Transition:
        from sahayak.agents.knowledge import answer

        ctx.emit("scheme.answered", state=self.name, topic=call.topic, scheme_id=call.scheme_id)
        reply, question = answer(call, ctx), self.after_answer_line(ctx)
        self.say(ctx, "clarify", (f"{reply[0]}\n\n{question[0]}", f"{reply[1]}\n\n{question[1]}"))
        return Transition.stay(f"answered {call.topic}")

    def after_answer_line(self, ctx: TurnContext) -> Line:
        return self.question_line(ctx)

    async def change(self, ctx: TurnContext, field: str) -> Transition:
        s = ctx.session
        if field == "name":
            if s.subject is None:
                return await self.enter(ctx)
            s.candidate, s.renaming, s.pending = s.subject.model_copy(), True, {}
            s.return_to = None
            return Transition.go("subject.new", reason="change the name")
        if field not in s.confirmed and field not in s.unknown and field not in s.pending:
            return await self.enter(ctx)
        s.confirmed.pop(field, None)
        s.queued.pop(field, None)
        s.queued = {**s.pending, **s.queued}
        s.queued.pop(field, None)
        s.pending, s.which_wrong, s.return_to = {}, False, None
        s.committed = [k for k in s.committed if k != field]
        s.unknown = [k for k in s.unknown if k != field]
        s.scheme_options, s.scheme_candidate, s.chosen_scheme, s.plan_step = [], None, None, None
        profile_changed(ctx)
        ctx.scratch["ask"] = field
        return await self.goto(ctx, "intake.ask", reason=f"change {field}")

    async def undo(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if s.subject is None or not s.committed:
            self.say(ctx, "clarify", cat(line(ctx, "undo.nothing"), self.question_line(ctx)))
            return Transition.stay("nothing to undo")
        key = s.committed.pop()
        s.pending = {key: s.confirmed.pop(key)}
        s.queued, s.which_wrong = {}, False
        profile_changed(ctx)
        return await self.goto(ctx, "intake.readback", reason="undo")
