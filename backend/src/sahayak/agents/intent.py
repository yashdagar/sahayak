from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from sahayak.agents.context import TurnContext
from sahayak.agents.states import AgentState, Transition


@dataclass(frozen=True)
class Intent:
    name: str
    confidence: float
    slots: dict[str, object] = field(default_factory=dict)


class IntentClassifier(ABC):
    @abstractmethod
    async def classify(self, text: str, ctx: TurnContext) -> Intent: ...


class UnroutedIntent(LookupError):
    pass


class LowConfidence(RuntimeError):
    def __init__(self, intent: Intent) -> None:
        super().__init__(f"{intent.name} at {intent.confidence:.2f}")
        self.intent = intent


class IntentRouter:
    def __init__(self, routes: dict[str, str], min_confidence: float = 0.6) -> None:
        self.routes = dict(routes)
        self.min_confidence = min_confidence

    def target(self, intent: Intent) -> str:
        if intent.confidence < self.min_confidence:
            raise LowConfidence(intent)
        try:
            return self.routes[intent.name]
        except KeyError:
            raise UnroutedIntent(intent.name) from None


class RoutingState(AgentState, ABC):
    def __init__(self, classifier: IntentClassifier, router: IntentRouter) -> None:
        self.classifier = classifier
        self.router = router

    async def handle(self, ctx: TurnContext) -> Transition:
        if ctx.user_text is None:
            return Transition.stay("nothing to classify")
        intent = await self.classifier.classify(ctx.user_text, ctx)
        ctx.emit("agent.intent", intent=intent.name, confidence=intent.confidence)
        ctx.memory["last_intent"] = intent
        return Transition.go(self.router.target(intent), reason=f"intent {intent.name}")
