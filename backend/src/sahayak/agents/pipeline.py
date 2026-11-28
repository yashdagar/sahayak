import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, ClassVar, Protocol

from sahayak.agents.context import TurnContext
from sahayak.agents.llm import LanguageModel, LanguageModelUnavailable, Message
from sahayak.agents.machine import StateMachine, TurnResult
from sahayak.agents.normalise import mask_aadhaar, normalise
from sahayak.agents.numbers import hint
from sahayak.agents.prompt import build_messages
from sahayak.agents.providers.chain import SWITCHES, AllProvidersUnavailable
from sahayak.agents.states import AgentState, Transition
from sahayak.agents.tools import (
    Rejection,
    Tool,
    ToolCallRejected,
    parse_tool_call,
    tool_schema,
)
from sahayak.dialog.understanding import UnderstandingUnavailable

logger = logging.getLogger("sahayak.agents")

NOT_UNDERSTOOD_HI = "Maaf kijiye, samajh nahi aaya. Ek baar phir boliye?"
NOT_UNDERSTOOD_EN = "Sorry, I did not understand. Could you say it once more?"


class Expects(StrEnum):
    open = "open"
    yes_no = "yes_no"
    number = "number"
    choice = "choice"
    document = "document"
    tap = "tap"


class ToolNotAllowed(RuntimeError):
    pass


@dataclass(frozen=True)
class PromptView:
    subject_name: str | None = None
    relation: str | None = None
    facts: dict[str, Any] | None = None


class Checkpoint(Protocol):
    async def save(self, result: TurnResult, ctx: TurnContext) -> None: ...


class ToolState(AgentState, ABC):
    allowed_tools: ClassVar[tuple[type[Tool], ...]]
    card: ClassVar[str] = ""
    expects: ClassVar[Expects] = Expects.open
    expects_otp: ClassVar[bool] = False

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        return self.allowed_tools

    def state_card(self, ctx: TurnContext) -> str:
        return self.card

    def expecting(self, ctx: TurnContext) -> Expects:
        return self.expects

    def prompt_view(self, ctx: TurnContext) -> PromptView:
        return PromptView()

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        """Problems with an allowed call (for example a fact key outside the catalog)."""
        return []

    async def not_understood(self, ctx: TurnContext) -> None:
        ctx.emit(
            "agent.speaking",
            kind="clarify",
            hi=NOT_UNDERSTOOD_HI,
            en=NOT_UNDERSTOOD_EN,
            expects=self.expecting(ctx).value,
            state=self.name,
        )

    async def reask(self, ctx: TurnContext, reason: str) -> None:
        return None

    async def handle(self, ctx: TurnContext) -> Transition:
        call, ctx.tool_call = ctx.tool_call, None
        if call is None:
            return await self.without_call(ctx)
        if type(call) not in self.tools(ctx):
            raise ToolNotAllowed(f"{call.name} is not allowed in {self.name}")
        return await self.apply(call, ctx)

    async def without_call(self, ctx: TurnContext) -> Transition:
        return Transition.stay("waiting for the user")

    @abstractmethod
    async def apply(self, call: Tool, ctx: TurnContext) -> Transition: ...


class TokenBudgetExceeded(UnderstandingUnavailable):
    pass


@dataclass(frozen=True)
class TokenBudget:
    per_session: int = 60_000
    memory_key: str = "llm_tokens"

    @staticmethod
    def estimate(text: str) -> int:
        return len(text) // 4 + 1

    def used(self, ctx: TurnContext) -> int:
        return int(ctx.memory.get(self.memory_key, 0))

    def reserve(self, ctx: TurnContext, tokens: int) -> None:
        if self.used(ctx) + tokens > self.per_session:
            raise TokenBudgetExceeded(
                "This conversation has used its language model budget. Start a new one."
            )
        self.charge(ctx, tokens)

    def charge(self, ctx: TurnContext, tokens: int) -> None:
        ctx.memory[self.memory_key] = self.used(ctx) + tokens


class TurnPipeline:
    def __init__(
        self,
        machine: StateMachine,
        model: LanguageModel,
        *,
        budget: TokenBudget | None = None,
        retries: int = 1,
        checkpoint: Checkpoint | None = None,
    ) -> None:
        self.machine = machine
        self.model = model
        self.budget = budget or TokenBudget()
        self.retries = retries
        self.checkpoint = checkpoint

    async def run(
        self, current: str | None, ctx: TurnContext, *, stt_confidence: float | None = None
    ) -> TurnResult:
        result = await self.turn(current, ctx, stt_confidence=stt_confidence)
        if self.checkpoint is not None:
            await self.checkpoint.save(result, ctx)
        return result

    async def turn(
        self, current: str | None, ctx: TurnContext, *, stt_confidence: float | None = None
    ) -> TurnResult:
        name = current or self.machine.initial
        state = self.machine.registry.get(name)
        listening = state if isinstance(state, ToolState) else None
        heard = normalise(
            ctx.user_text,
            expects_otp=listening is not None and listening.expects_otp,
            stt_confidence=stt_confidence,
        )
        ctx.user_text = heard.text
        if heard.masked:
            ctx.emit("input.masked", state=name, kinds=[kind.value for kind in heard.masked])
        if listening is None:
            return await self.machine.run(current, ctx)
        if heard.reask is not None:
            ctx.emit("agent.reask", state=name, reason=heard.reask.value)
            await listening.reask(ctx, heard.reask.value)
            return TurnResult(state=name, trail=[name])
        call = await self.understand(listening, ctx)
        if call is None:
            await listening.not_understood(ctx)
            return TurnResult(state=name, trail=[name])
        ctx.tool_call = call
        return await self.machine.run(current, ctx)

    async def understand(self, state: ToolState, ctx: TurnContext) -> Tool | None:
        allowed = state.tools(ctx)
        view = state.prompt_view(ctx)
        heard = ctx.user_text or ""
        numbers = hint(heard)
        messages = build_messages(
            state_card=state.state_card(ctx),
            tools=[tool.name for tool in allowed],
            expects=state.expecting(ctx).value,
            memory=ctx.memory,
            user_text=f"{heard}\n({numbers})" if numbers else heard,
            subject_name=view.subject_name,
            relation=view.relation,
            facts=view.facts,
        )
        schema = tool_schema(allowed)
        for attempt in range(1, self.retries + 2):
            raw = await self.complete(messages, schema, ctx)
            try:
                call = parse_tool_call(raw, allowed)
                problems = state.validate(call, ctx)
                if problems:
                    raise ToolCallRejected(Rejection.not_in_catalog, problems, tool=call.name)
            except ToolCallRejected as exc:
                ctx.emit(
                    "tool.rejected",
                    state=state.name,
                    tool=exc.tool,
                    reason=exc.reason.value,
                    attempt=attempt,
                )
                logger.info(
                    "tool.rejected",
                    extra={
                        "fields": {
                            "state": state.name,
                            "tool": exc.tool,
                            "reason": exc.reason.value,
                            "attempt": attempt,
                        }
                    },
                )
                messages = [
                    *messages,
                    Message(
                        role="user",
                        content="Your last reply was rejected: "
                        + " ".join(exc.problems)
                        + " Reply again with exactly one allowed tool call as JSON.",
                    ),
                ]
                continue
            ctx.emit("tool.accepted", state=state.name, tool=call.name)
            ctx.memory.setdefault("history", []).append(
                {"role": "user", "content": ctx.user_text or ""}
            )
            return call
        return None

    async def complete(
        self, messages: list[Message], schema: dict[str, object], ctx: TurnContext
    ) -> str:
        safe = [Message(role=m.role, content=mask_aadhaar(m.content)) for m in messages]
        sent = sum(self.budget.estimate(m.content) for m in safe)
        sent += self.budget.estimate(json.dumps(schema))
        self.budget.reserve(ctx, sent)
        switches: list[tuple[str, str]] = []
        token = SWITCHES.set(switches)
        try:
            raw = await self.model.complete(safe, json_schema=schema)
        except AllProvidersUnavailable as exc:
            raise UnderstandingUnavailable(str(exc), retry_after=exc.retry_after) from None
        except LanguageModelUnavailable as exc:
            raise UnderstandingUnavailable(str(exc)) from None
        finally:
            SWITCHES.reset(token)
        for previous, now in switches:
            ctx.emit("llm.provider_switched", **{"from": previous, "to": now})
        received = self.budget.estimate(raw)
        self.budget.charge(ctx, received)
        provider = switches[-1][1] if switches else getattr(self.model, "name", None)
        if provider is None and hasattr(self.model, "names"):
            provider = self.model.names[0]
        logger.info(
            "llm.usage",
            extra={
                "fields": {
                    "conversation_id": ctx.conversation_id,
                    "provider": provider,
                    "input_tokens": sent,
                    "output_tokens": received,
                }
            },
        )
        return raw
