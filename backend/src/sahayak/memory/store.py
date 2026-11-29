from dataclasses import dataclass, field
from typing import Any, Protocol


class MemoryStore(Protocol):
    async def remember(self, person: str, text: str, meta: dict[str, Any]) -> None: ...

    async def recall(self, person: str, query: str) -> list[dict[str, Any]]: ...


@dataclass
class MemoryFake:
    """Held in memory: the stand-in for Mem0 in tests."""

    saved: list[tuple[str, str, dict[str, Any]]] = field(default_factory=list)

    async def remember(self, person: str, text: str, meta: dict[str, Any]) -> None:
        self.saved.append((person, text, meta))

    async def recall(self, person: str, query: str) -> list[dict[str, Any]]:
        return [m for p, _, m in self.saved if p == person]
