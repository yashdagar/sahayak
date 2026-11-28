from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Protocol

from sahayak.eligibility.schemes import Field


class Reply(StrEnum):
    yes = "yes"
    no = "no"


class Command(StrEnum):
    pause = "pause"
    resume = "resume"
    cancel = "cancel"
    repeat = "repeat"


@dataclass
class Extraction:
    facts: dict[Field, object] = field(default_factory=dict)
    unknown: set[Field] = field(default_factory=set)
    reply: Reply | None = None
    command: Command | None = None


@dataclass(frozen=True)
class DialogView:
    phase: str
    expecting: Field | None
    profile: dict[str, Any]
    pending: dict[str, Any]
    unknown: list[str]
    last_question_hi: str
    last_question_en: str


class UnderstandingUnavailable(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class Understander(Protocol):
    async def understand(self, text: str, view: DialogView) -> Extraction: ...


class NoModelUnderstander:
    async def understand(self, text: str, view: DialogView) -> Extraction:
        raise UnderstandingUnavailable(
            "LLM key not set. Add GROQ_API_KEY or GEMINI_API_KEY to .env and restart."
        )
