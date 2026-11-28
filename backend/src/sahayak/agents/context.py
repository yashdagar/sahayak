from dataclasses import dataclass, field
from typing import Any

from sahayak.agents.tools import Tool
from sahayak.dialog.engine import Event


@dataclass
class TurnContext:
    conversation_id: str
    user_id: str
    user_text: str | None
    memory: dict[str, Any] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    trail: list[str] = field(default_factory=list)
    tool_call: Tool | None = None

    def emit(self, type_: str, **payload: Any) -> None:
        self.events.append(Event(type=type_, payload=payload))
