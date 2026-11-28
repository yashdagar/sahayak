from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal, Protocol

from sahayak.eligibility.schemes import Field


class Reply(StrEnum):
    yes = "yes"
    no = "no"


class Command(StrEnum):
    pause = "pause"
    resume = "resume"
    cancel = "cancel"
    repeat = "repeat"


Asking = Field | Literal["name"]


@dataclass(frozen=True)
class Name:
    hi: str
    en: str


@dataclass
class Extraction:
    facts: dict[Field, object] = field(default_factory=dict)
    unknown: set[Field] = field(default_factory=set)
    reply: Reply | None = None
    command: Command | None = None
    name: Name | None = None


@dataclass(frozen=True)
class DialogView:
    phase: str
    expecting: Asking | None
    profile: dict[str, Any]
    pending: dict[str, Any]
    unknown: list[str]
    last_question_hi: str
    last_question_en: str


NO_LLM_KEY = "LLM key not set. Add GROQ_API_KEY or GEMINI_API_KEY to .env and restart."


class UnderstandingUnavailable(Exception):
    def __init__(self, detail: str, retry_after: float | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        self.retry_after = retry_after


class Understander(Protocol):
    async def understand(self, text: str, view: DialogView) -> Extraction: ...


class NoModelUnderstander:
    async def understand(self, text: str, view: DialogView) -> Extraction:
        raise UnderstandingUnavailable(NO_LLM_KEY)
