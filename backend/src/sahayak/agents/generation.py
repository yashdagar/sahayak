from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum

from sahayak.agents.context import TurnContext


class UtteranceKind(StrEnum):
    greeting = "greeting"
    welcome = "welcome"
    question = "question"
    readback = "readback"
    answer = "answer"
    result = "result"
    clarify = "clarify"


OPENING_KINDS = frozenset({UtteranceKind.greeting, UtteranceKind.welcome})


@dataclass(frozen=True)
class GenerationRequest:
    kind: UtteranceKind
    purpose: str
    facts: dict[str, object] = field(default_factory=dict)
    follow_up_question: str | None = None
    feedback: tuple[str, ...] = ()


@dataclass(frozen=True)
class Generation:
    kind: UtteranceKind
    hi: str
    en: str


class GenerationAgent(ABC):
    @abstractmethod
    async def generate(self, request: GenerationRequest, ctx: TurnContext) -> Generation: ...
