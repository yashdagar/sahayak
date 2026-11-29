import json
import logging
import re
from collections.abc import Iterator

import pytest

from sahayak.agents.context import TurnContext
from sahayak.agents.machine import StateMachine
from sahayak.agents.pipeline import (
    Expects,
    TokenBudget,
    TokenBudgetExceeded,
    ToolState,
    TurnPipeline,
)
from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from sahayak.agents.session import Spoken
from sahayak.agents.states import AgentState, StateRegistry, Transition
from sahayak.agents.tools import Confirm, RecordFacts, Say, Tool
from sahayak.core.logging import JsonFormatter
from sahayak.dialog.understanding import UnderstandingUnavailable
from tests.scripted import ScriptedModel, tool_call

TWELVE_DIGITS = re.compile(r"\d(?:\D{0,3}\d){11}")
YES = tool_call("confirm", answer="yes")


class Readback(ToolState):
    name = "intake.readback"
    allowed_tools = (Confirm, RecordFacts, Say)
    card = "You read back the facts. haan -> confirm(yes)."
    expects = Expects.yes_no

    def __init__(self) -> None:
        self.applied: list[Tool] = []

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        self.applied.append(call)
        if isinstance(call, Confirm) and call.answer == "yes":
            return Transition.wait_for_user("intake.ask", reason="confirmed")
        return Transition.stay("read back again")


class Ask(ToolState):
    name = "intake.ask"
    allowed_tools = (RecordFacts, Say)

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        return Transition.stay()


class Otp(ToolState):
    name = "submit.otp"
    allowed_tools = (Say,)
    expects = Expects.tap
    expects_otp = True

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        return Transition.stay()


class Check(AgentState):
    name = "docs.check"

    async def handle(self, ctx: TurnContext) -> Transition:
        return Transition.go("intake.readback", reason="checked")


def pipeline(
    model: ScriptedModel | ProviderChain, budget: TokenBudget | None = None
) -> tuple[TurnPipeline, Readback]:
    readback = Readback()
    registry = StateRegistry()
    for state in (readback, Ask(), Otp(), Check()):
        registry.register(state)
    machine = StateMachine(registry, initial="intake.readback")
    return TurnPipeline(machine, model, budget=budget), readback


def turn(text: str | None) -> TurnContext:
    return TurnContext(conversation_id="c1", user_id="u1", user_text=text)


def types(ctx: TurnContext) -> list[str]:
    return [e.type for e in ctx.events]


def payloads(ctx: TurnContext) -> str:
    return json.dumps([e.payload for e in ctx.events], ensure_ascii=False)


def model_input(model: ScriptedModel) -> str:
    return " ".join(m.content for call in model.calls for m in call)


@pytest.fixture
def log_lines() -> Iterator[list[str]]:
    lines: list[str] = []

    class Collect(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(self.format(record))

    handler = Collect()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger("sahayak")
    root.addHandler(handler)
    previous = root.level
    root.setLevel(logging.DEBUG)
    yield lines
    root.removeHandler(handler)
    root.setLevel(previous)


async def test_a_disallowed_tool_is_rejected_retried_and_never_executed() -> None:
    model = ScriptedModel(tool_call("switch_intent", intent="cancel"), YES)
    pipe, readback = pipeline(model)
    ctx = turn("haan")

    await pipe.run("intake.readback", ctx)

    assert readback.applied == [Confirm(tool="confirm", answer="yes")]
    rejected = next(e for e in ctx.events if e.type == "tool.rejected")
    assert rejected.payload == {
        "state": "intake.readback",
        "tool": "switch_intent",
        "reason": "not_allowed",
        "attempt": 1,
    }
    assert "switch_intent is not allowed here" in model.calls[1][-1].content


async def test_a_spoken_aadhaar_number_never_reaches_the_model() -> None:
    model = ScriptedModel(tool_call("say", text_hi="Number bolna nahi hai.", purpose="redirect"))
    pipe, _ = pipeline(model)
    ctx = turn("mera aadhaar 1234 5678 9012 hai")

    await pipe.run("intake.readback", ctx)

    assert not TWELVE_DIGITS.search(model_input(model))
    assert "[aadhaar]" in model.calls[0][-1].content
    assert ctx.events[0].type == "input.masked"
    assert ctx.events[0].payload["kinds"] == ["aadhaar"]


async def test_no_event_log_or_model_input_contains_a_twelve_digit_number(
    log_lines: list[str],
) -> None:
    groq = ScriptedModel(RateLimited("groq", 5), name="groq")
    gemini = ScriptedModel(
        tool_call("record_facts", about="subject", facts={"aadhaar": "123456789012"}),
        tool_call("say", text_hi="Number screen par dabaiye.", purpose="redirect"),
        name="gemini",
    )
    pipe, _ = pipeline(ProviderChain([groq, gemini]))
    ctx = turn("aadhaar १२३४-५६७८-९०१२, umar 64")
    ctx.memory["history"] = [{"role": "user", "content": "pichla 2345 6789 0123"}]

    await pipe.run("intake.readback", ctx)

    assert any("llm.provider_switched" in line for line in log_lines)
    assert any("tool.rejected" in line for line in log_lines)
    assert not TWELVE_DIGITS.search(payloads(ctx))
    assert not TWELVE_DIGITS.search(" ".join(log_lines))
    assert not TWELVE_DIGITS.search(model_input(gemini))
    assert ctx.memory["history"][-1]["content"] == "aadhaar [aadhaar], umar 64"


async def test_an_unavailable_model_fails_the_turn_with_understanding_unavailable() -> None:
    pipe, _ = pipeline(ProviderChain([ScriptedModel(RateLimited("groq", 9), name="groq")]))

    with pytest.raises(UnderstandingUnavailable) as unavailable:
        await pipe.run("intake.readback", turn("haan"))

    assert unavailable.value.retry_after == 9


async def test_the_token_budget_stops_the_turn_before_the_model_is_called() -> None:
    model = ScriptedModel(YES)
    pipe, _ = pipeline(model, budget=TokenBudget(per_session=1000))
    ctx = turn("haan")
    ctx.memory["llm_tokens"] = 990

    with pytest.raises(TokenBudgetExceeded):
        await pipe.run("intake.readback", ctx)

    assert model.calls == []


async def test_a_turn_that_says_nothing_repeats_the_last_question() -> None:
    model = ScriptedModel(tool_call("say", text_hi="ठीक है", purpose="clarify"))
    pipe, _ = pipeline(model)
    ctx = turn("hmm")
    ctx.session.last = Spoken(kind="readback", hi="क्या यह सही है?", en="Is that right?")

    await pipe.run("intake.readback", ctx)

    spoken = [e.payload for e in ctx.events if e.type == "agent.speaking"]
    assert [p["en"] for p in spoken] == ["Is that right?"]
    assert "turn.silent" in types(ctx)
