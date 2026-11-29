import json
import logging
import re
from collections.abc import Iterator

import pytest

from sahayak.agents.context import TurnContext
from sahayak.agents.llm import Message
from sahayak.agents.machine import StateMachine
from sahayak.agents.pipeline import (
    NOT_UNDERSTOOD_HI,
    Expects,
    TokenBudget,
    TokenBudgetExceeded,
    ToolNotAllowed,
    ToolState,
    TurnPipeline,
)
from sahayak.agents.providers.base import RateLimited
from sahayak.agents.providers.chain import ProviderChain
from sahayak.agents.session import Spoken
from sahayak.agents.states import AgentState, StateRegistry, Transition
from sahayak.agents.tools import Confirm, RecordFacts, Say, SwitchIntent, Tool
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


async def test_an_allowed_tool_call_is_applied_by_the_state() -> None:
    model = ScriptedModel(YES)
    pipe, readback = pipeline(model)
    ctx = turn("haan ji")

    result = await pipe.run("intake.readback", ctx)

    assert result.state == "intake.ask"
    assert readback.applied == [Confirm(tool="confirm", answer="yes")]
    assert types(ctx) == ["tool.accepted", "agent.transition"]


async def test_the_model_sees_the_state_card_the_allowed_tools_and_the_user_text() -> None:
    model = ScriptedModel(YES)
    pipe, _ = pipeline(model)

    await pipe.run("intake.readback", turn("  haan   ji "))
    system, *_, user = model.calls[0]

    assert "You read back the facts." in system.content
    assert "TOOLS YOU MAY USE NOW: confirm, record_facts, say" in system.content
    assert "WAITING FOR: yes_no" in system.content
    assert user == Message(role="user", content="haan ji")


async def test_the_schema_sent_to_the_model_has_only_the_states_tools() -> None:
    model = ScriptedModel(YES)
    pipe, _ = pipeline(model)

    await pipe.run("intake.readback", turn("haan"))
    schema = json.dumps(model.schemas[0])

    assert '"confirm"' in schema
    assert '"switch_intent"' not in schema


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


async def test_malformed_json_is_retried_once_with_the_error() -> None:
    model = ScriptedModel("haan, confirm", YES)
    pipe, readback = pipeline(model)

    result = await pipe.run("intake.readback", turn("haan"))

    assert result.state == "intake.ask"
    assert len(model.calls) == 2
    assert "Not valid JSON" in model.calls[1][-1].content
    assert len(readback.applied) == 1


async def test_after_one_failed_retry_the_user_hears_samajh_nahi_aaya() -> None:
    model = ScriptedModel("not json", '{"tool": "confirm", "answer": "maybe"}', YES)
    pipe, readback = pipeline(model)
    ctx = turn("hmm")

    result = await pipe.run("intake.readback", ctx)

    assert result.state == "intake.readback"
    assert readback.applied == []
    assert len(model.calls) == 2
    assert types(ctx) == ["tool.rejected", "tool.rejected", "agent.speaking"]
    assert ctx.events[-1].payload["hi"] == NOT_UNDERSTOOD_HI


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


async def test_an_otp_is_masked_in_a_state_that_expects_one() -> None:
    model = ScriptedModel(tool_call("say", text_hi="Keypad par dabaiye.", purpose="redirect"))
    pipe, _ = pipeline(model)
    ctx = turn("OTP 4 8 2 9 1 3 hai")

    await pipe.run("submit.otp", ctx)

    assert model.calls[0][-1].content == "OTP [otp] hai"
    assert "4829" not in payloads(ctx)
    assert ctx.events[0].payload["kinds"] == ["otp"]


async def test_digits_are_not_masked_as_an_otp_in_other_states() -> None:
    model = ScriptedModel(tool_call("record_facts", about="subject", facts={"age": 64}))
    pipe, _ = pipeline(model)

    await pipe.run("intake.ask", turn("umar 6400 nahi, 64"))

    assert model.calls[0][-1].content == "umar 6400 nahi, 64"


async def test_empty_text_asks_again_without_calling_the_model() -> None:
    model = ScriptedModel()
    pipe, _ = pipeline(model)
    ctx = turn("   ")

    result = await pipe.run("intake.readback", ctx)

    assert result.state == "intake.readback"
    assert model.calls == []
    assert ctx.events[0].type == "agent.reask"
    assert ctx.events[0].payload["reason"] == "empty"


async def test_low_speech_confidence_asks_again_without_calling_the_model() -> None:
    model = ScriptedModel()
    pipe, _ = pipeline(model)
    ctx = turn("haan")

    await pipe.run("intake.readback", ctx, stt_confidence=0.3)

    assert model.calls == []
    assert ctx.events[0].payload["reason"] == "low_confidence"


async def test_a_system_state_runs_without_the_model() -> None:
    model = ScriptedModel()
    pipe, readback = pipeline(model)

    result = await pipe.run("docs.check", turn(None))

    assert result.state == "intake.readback"
    assert model.calls == []
    assert readback.applied == []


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


async def test_tokens_used_are_counted_on_the_session() -> None:
    model = ScriptedModel(YES)
    pipe, _ = pipeline(model)
    ctx = turn("haan")

    await pipe.run("intake.readback", ctx)

    assert ctx.memory["llm_tokens"] > 0


async def test_only_the_last_four_turns_are_sent_as_history() -> None:
    model = ScriptedModel(YES)
    pipe, _ = pipeline(model)
    ctx = turn("haan")
    ctx.memory["history"] = [{"role": "user", "content": f"turn {i}"} for i in range(6)]

    await pipe.run("intake.readback", ctx)

    assert [m.content for m in model.calls[0][1:-1]] == ["turn 2", "turn 3", "turn 4", "turn 5"]


async def test_a_state_refuses_a_disallowed_call_even_if_one_is_handed_to_it() -> None:
    ctx = turn("haan")
    ctx.tool_call = SwitchIntent(tool="switch_intent", intent="cancel")

    with pytest.raises(ToolNotAllowed):
        await Readback().handle(ctx)


async def test_a_turn_that_says_nothing_repeats_the_last_question() -> None:
    model = ScriptedModel(tool_call("say", text_hi="ठीक है", purpose="clarify"))
    pipe, _ = pipeline(model)
    ctx = turn("hmm")
    ctx.session.last = Spoken(kind="readback", hi="क्या यह सही है?", en="Is that right?")

    await pipe.run("intake.readback", ctx)

    spoken = [e.payload for e in ctx.events if e.type == "agent.speaking"]
    assert [p["en"] for p in spoken] == ["Is that right?"]
    assert "turn.silent" in types(ctx)
