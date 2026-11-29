from dataclasses import dataclass, field
from typing import Any

from sahayak.agents.applications import Applications, MemoryApplications
from sahayak.agents.session import Session
from sahayak.agents.tools import Tool
from sahayak.dialog.events import Event
from sahayak.memory.store import MemoryStore
from sahayak.people.directory import MemoryPeople, PeopleDirectory
from sahayak.portal.adapter import PortalAdapter


@dataclass
class TurnContext:
    conversation_id: str
    user_id: str
    user_text: str | None
    memory: dict[str, Any] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    trail: list[str] = field(default_factory=list)
    tool_call: Tool | None = None
    session: Session = field(default_factory=Session)
    people: PeopleDirectory = field(default_factory=MemoryPeople)
    applications: Applications = field(default_factory=MemoryApplications)
    portal: PortalAdapter | None = None
    collect_documents: bool = False
    memory_store: MemoryStore | None = None
    scratch: dict[str, Any] = field(default_factory=dict)
    action: dict[str, Any] | None = None

    def emit(self, type_: str, **payload: Any) -> None:
        self.events.append(Event(type=type_, payload=payload))
