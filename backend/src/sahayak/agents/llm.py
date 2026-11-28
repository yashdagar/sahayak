from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class Message:
    role: Role
    content: str


class LanguageModelUnavailable(RuntimeError):
    pass


class LanguageModel(Protocol):
    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str: ...
