"""PAUSED, HELP and the cancel question: each remembers `return_to` and hands back to it."""

from typing import ClassVar

from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.pipeline import Expects, PromptView
from sahayak.agents.session import Session
from sahayak.agents.speech import line, speak
from sahayak.agents.states import AgentState, StateRegistry, Transition
from sahayak.agents.templates import Line, pair
from sahayak.agents.tools import Confirm, Say, SwitchIntent, Tool

RESUME_CARD = """The conversation is on hold.
"aage", "chalo", "shuru karo" -> switch_intent(resume).
An answer to the question above -> use the tools as described above."""

HELP_CARD = """You just told the user the three things you do: find schemes, fill in forms, and
tell the status of a form, and asked which one they want. Their reply picks one:
finding schemes or filling a form ("yojana dhoondhni hai", "form bharna hai", "pehla")
-> switch_intent(intent="apply", scheme_focus=[]); the status of a form -> switch_intent(track).
Never return switch_intent(help) here."""


class Overlay(FlowState):
    overlay = True
    allowed_tools: ClassVar[tuple[type[Tool], ...]] = (SwitchIntent, Say)
    own_intents = frozenset({"resume"})

    def __init__(self, registry: StateRegistry) -> None:
        self.registry = registry

    def back_to(self, ctx: TurnContext) -> str:
        return ctx.session.return_to or "welcome.greet"

    def target(self, ctx: TurnContext) -> FlowState:
        state = self.registry.get(self.back_to(ctx))
        assert isinstance(state, FlowState)
        return state

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        tools = list(self.target(ctx).tools(ctx))
        tools += [t for t in self.allowed_tools if t not in tools]
        return tuple(tools)

    def state_card(self, ctx: TurnContext) -> str:
        return self.target(ctx).state_card(ctx) + "\n" + RESUME_CARD

    def prompt_view(self, ctx: TurnContext) -> PromptView:
        return self.target(ctx).prompt_view(ctx)

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        return self.target(ctx).validate(call, ctx)

    def resume(self, ctx: TurnContext) -> Transition:
        to = self.back_to(ctx)
        ctx.session.return_to = None
        return Transition.go(to, reason="resume")

    def forward(self, call: Tool, ctx: TurnContext) -> Transition:
        accepts = type(call) in self.target(ctx).tools(ctx)
        transition = self.resume(ctx)
        if accepts:
            ctx.tool_call = call
        return transition

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, SwitchIntent) and call.intent == "resume":
            return self.resume(ctx)
        return self.forward(call, ctx)


class Paused(Overlay):
    name = "paused"
    own_intents = frozenset({"resume", "pause"})

    async def enter(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "paused", line(ctx, "paused"), expects=Expects.open)
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, SwitchIntent) and call.intent == "pause":
            return await self.enter(ctx)
        return await super().apply(call, ctx)


class Help(Overlay):
    name = "help"

    def back_to(self, ctx: TurnContext) -> str:
        return ctx.session.return_to or "welcome.greet"

    def target(self, ctx: TurnContext) -> FlowState:
        name = self.back_to(ctx)
        state = self.registry.get(name if name.startswith("subject.") else "welcome.greet")
        assert isinstance(state, FlowState)
        return state

    def state_card(self, ctx: TurnContext) -> str:
        return super().state_card(ctx) + "\n" + HELP_CARD

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if isinstance(call, SwitchIntent) and call.intent == "help":
            return ["intent: you just explained what you do. Map the reply to apply or track."]
        return super().validate(call, ctx)

    async def enter(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "question", line(ctx, "help"), expects=Expects.open)
        return Transition.stay()

    def forward(self, call: Tool, ctx: TurnContext) -> Transition:
        target = self.target(ctx)
        ctx.session.return_to = None
        if type(call) in target.tools(ctx):
            ctx.tool_call = call
        return Transition.go(target.name, reason="routed from help")


class CancelConfirm(Overlay):
    name = "cancel.confirm"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    card = """You asked whether to really stop the conversation.
haan / band karo -> confirm(yes). nahi / chalo aage -> confirm(no)."""

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        return self.allowed_tools

    def state_card(self, ctx: TurnContext) -> str:
        return self.card

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        return []

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "question", line(ctx, "cancel.ask"))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, Confirm) and call.answer == "yes":
            ctx.session.return_to = None
            self.say(ctx, "cancelled", line(ctx, "cancelled"), expects=Expects.open)
            return Transition.wait_for_user("cancelled", reason="cancelled")
        if isinstance(call, Confirm | SwitchIntent):
            return self.resume(ctx)
        return await self.enter(ctx)


class DeleteConfirm(Overlay):
    name = "delete.confirm"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    card = """You asked whether to erase everything saved about this person and their family.
haan / mita do -> confirm(yes). nahi / rehne do -> confirm(no)."""

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        return self.allowed_tools

    def state_card(self, ctx: TurnContext) -> str:
        return self.card

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        return []

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "question", line(ctx, "delete.ask"))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, Confirm) and call.answer == "yes":
            await ctx.people.erase(ctx.conversation_id)
            fresh = Session()
            for field in Session.model_fields:
                setattr(ctx.session, field, getattr(fresh, field))
            ctx.memory.clear()
            ctx.emit("data.erased")
            self.say(ctx, "cancelled", line(ctx, "delete.done"), expects=Expects.open)
            return Transition.wait_for_user("cancelled", reason="everything erased")
        if isinstance(call, Confirm | SwitchIntent):
            return self.resume(ctx)
        return await self.enter(ctx)


class Closed(AgentState):
    """A finished or cancelled conversation: every later turn hears the same line, nothing runs."""

    def __init__(self, name: str) -> None:
        self.name = name  # type: ignore[misc]

    async def handle(self, ctx: TurnContext) -> Transition:
        speak(ctx, self.name, "finished", pair("finished"), Expects.open.value)
        return Transition.stay("closed")


def states(registry: StateRegistry) -> tuple[AgentState, ...]:
    return (
        Paused(registry),
        Help(registry),
        CancelConfirm(registry),
        DeleteConfirm(registry),
        Closed("done"),
        Closed("cancelled"),
    )
