import pytest

from sahayak.agents.context import TurnContext
from sahayak.agents.evaluation import (
    CheckedGenerator,
    GenerationRejected,
    OpeningEndsWithQuestion,
    RulesOnlyEvaluator,
    ends_with_question,
)
from sahayak.agents.generation import (
    Generation,
    GenerationAgent,
    GenerationRequest,
    UtteranceKind,
)
from sahayak.agents.intent import (
    Intent,
    IntentClassifier,
    IntentRouter,
    LowConfidence,
    RoutingState,
    UnroutedIntent,
)
from sahayak.agents.machine import StateMachine, TooManyHops
from sahayak.agents.states import AgentState, StateRegistry, Transition, UnknownState


def ctx(text: str | None = "hello") -> TurnContext:
    return TurnContext(conversation_id="c1", user_id="u1", user_text=text)


class Echo(AgentState):
    name = "echo"

    async def handle(self, ctx: TurnContext) -> Transition:
        ctx.emit("agent.speaking", text=ctx.user_text)
        return Transition.stay()


class Hop(AgentState):
    def __init__(self, name: str, to: str | None, now: bool = True) -> None:
        self.name = name  # type: ignore[misc]
        self.to = to
        self.now = now
        self.entered = 0
        self.exited = 0

    async def on_enter(self, ctx: TurnContext) -> None:
        self.entered += 1

    async def on_exit(self, ctx: TurnContext) -> None:
        self.exited += 1

    async def handle(self, ctx: TurnContext) -> Transition:
        if self.to is None:
            return Transition.stay()
        if self.now:
            return Transition.go(self.to)
        return Transition.wait_for_user(self.to)


def registry(*states: AgentState) -> StateRegistry:
    r = StateRegistry()
    for s in states:
        r.register(s)
    return r


class Nameless(AgentState):
    async def handle(self, ctx: TurnContext) -> Transition:
        return Transition.stay()


def test_a_state_without_a_name_cannot_be_registered() -> None:
    with pytest.raises(TypeError):
        registry(Nameless())


def test_state_names_are_unique_in_a_registry() -> None:
    with pytest.raises(ValueError, match="already registered"):
        registry(Echo(), Echo())


def test_an_unknown_state_name_is_an_error_not_a_silent_default() -> None:
    with pytest.raises(UnknownState):
        registry(Echo()).get("missing")


def test_the_machine_refuses_an_initial_state_that_does_not_exist() -> None:
    with pytest.raises(UnknownState):
        StateMachine(registry(Echo()), initial="missing")


async def test_a_turn_runs_the_current_state() -> None:
    turn = ctx("namaste")

    result = await StateMachine(registry(Echo()), initial="echo").run(None, turn)

    assert result.state == "echo"
    assert turn.events[0].payload == {"text": "namaste"}


async def test_an_immediate_transition_runs_the_next_state_in_the_same_turn() -> None:
    a, b = Hop("a", "b"), Hop("b", None)
    turn = ctx()

    result = await StateMachine(registry(a, b), initial="a").run(None, turn)

    assert result.trail == ["a", "b"]
    assert result.state == "b"
    assert (a.exited, b.entered) == (1, 1)


async def test_waiting_for_the_user_stops_the_turn_in_the_next_state() -> None:
    a, b = Hop("a", "b", now=False), Hop("b", None)

    result = await StateMachine(registry(a, b), initial="a").run(None, ctx())

    assert result.state == "b"
    assert result.trail == ["a"]


async def test_a_saved_state_name_resumes_where_the_user_left_off() -> None:
    a, b = Hop("a", "b"), Hop("b", None)

    result = await StateMachine(registry(a, b), initial="a").run("b", ctx())

    assert result.trail == ["b"]


async def test_a_loop_between_states_is_stopped() -> None:
    with pytest.raises(TooManyHops):
        await StateMachine(registry(Hop("a", "b"), Hop("b", "a")), initial="a", max_hops=4).run(
            None, ctx()
        )


async def test_every_transition_is_recorded_as_an_event() -> None:
    turn = ctx()

    await StateMachine(registry(Hop("a", "b"), Hop("b", None)), initial="a").run(None, turn)

    moves = [(e.payload["state"], e.payload["to"]) for e in turn.events]
    assert moves == [("a", "b"), ("b", None)]


class FixedClassifier(IntentClassifier):
    def __init__(self, intent: Intent) -> None:
        self.intent = intent

    async def classify(self, text: str, ctx: TurnContext) -> Intent:
        return self.intent


class Router(RoutingState):
    name = "router"


async def test_a_routing_state_sends_the_turn_to_the_state_for_the_intent() -> None:
    route = Router(FixedClassifier(Intent("apply", 0.9)), IntentRouter({"apply": "echo"}))
    turn = ctx("mujhe pension chahiye")

    result = await StateMachine(registry(route, Echo()), initial="router").run(None, turn)

    assert result.trail == ["router", "echo"]
    assert turn.events[0].type == "agent.intent"


def test_an_intent_with_no_route_is_an_error() -> None:
    with pytest.raises(UnroutedIntent):
        IntentRouter({"apply": "x"}).target(Intent("track", 0.99))


def test_a_low_confidence_intent_is_not_routed() -> None:
    with pytest.raises(LowConfidence):
        IntentRouter({"apply": "x"}, min_confidence=0.7).target(Intent("apply", 0.5))


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("क्या आप अपने बारे में बताएँगे?", True),
        ("Shall we begin? ", True),
        ("Ready\uff1f", True),
        ("नमस्ते, मैं सहायक हूँ।", False),
        ("Is it? Welcome.", False),
    ],
)
def test_question_endings(text: str, expected: bool) -> None:
    assert ends_with_question(text) is expected


def request(kind: UtteranceKind = UtteranceKind.greeting) -> GenerationRequest:
    return GenerationRequest(kind=kind, purpose="open the conversation")


def test_a_greeting_without_a_closing_question_fails_evaluation() -> None:
    plain = Generation(UtteranceKind.greeting, "नमस्ते।", "Namaste.")

    assert len(OpeningEndsWithQuestion().check(plain, request())) == 2


def test_the_question_rule_only_applies_to_greetings_and_welcomes() -> None:
    result = Generation(UtteranceKind.result, "आप योग्य हैं।", "You qualify.")

    assert OpeningEndsWithQuestion().check(result, request(UtteranceKind.result)) == []


class ScriptedGenerator(GenerationAgent):
    def __init__(self, *outputs: Generation) -> None:
        self.outputs = list(outputs)
        self.requests: list[GenerationRequest] = []

    async def generate(self, request: GenerationRequest, ctx: TurnContext) -> Generation:
        self.requests.append(request)
        return self.outputs.pop(0)


async def test_a_rejected_draft_is_regenerated_with_the_evaluators_feedback() -> None:
    generator = ScriptedGenerator(
        Generation(UtteranceKind.greeting, "नमस्ते।", "Namaste."),
        Generation(UtteranceKind.greeting, "नमस्ते! आपकी उम्र क्या है?", "Namaste! How old are you?"),
    )
    checked = CheckedGenerator(generator, RulesOnlyEvaluator())

    final = await checked.generate(request(), ctx())

    assert final.en.endswith("?")
    assert generator.requests[0].feedback == ()
    assert generator.requests[1].feedback


async def test_a_draft_that_never_passes_is_rejected_not_sent() -> None:
    bad = Generation(UtteranceKind.welcome, "स्वागत है।", "Welcome.")
    checked = CheckedGenerator(ScriptedGenerator(bad, bad, bad), RulesOnlyEvaluator(), attempts=3)

    with pytest.raises(GenerationRejected):
        await checked.generate(request(UtteranceKind.welcome), ctx())


async def test_every_evaluation_is_recorded_as_an_event() -> None:
    good = Generation(UtteranceKind.greeting, "नमस्ते! शुरू करें?", "Namaste! Shall we start?")
    turn = ctx()

    await CheckedGenerator(ScriptedGenerator(good), RulesOnlyEvaluator()).generate(request(), turn)

    assert [e.type for e in turn.events] == ["agent.evaluated"]
    assert turn.events[0].payload["passed"] is True
