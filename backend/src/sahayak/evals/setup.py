from typing import Any

from sahayak.agents.context import TurnContext
from sahayak.agents.flow import build_machine
from sahayak.agents.pipeline import ToolState
from sahayak.agents.session import Session
from sahayak.agents.states import AgentState
from sahayak.people.directory import MemoryPeople

MACHINE = build_machine()


def state_for(row: dict[str, Any]) -> ToolState:
    state: AgentState = MACHINE.registry.get(row["state"])
    if not isinstance(state, ToolState):
        raise TypeError(f"{row['state']} does not take a model reply")
    return state


def context_for(row: dict[str, Any]) -> TurnContext:
    return TurnContext(
        conversation_id="eval",
        user_id="eval",
        user_text=row["utterance"],
        session=Session.model_validate(row["session"]),
        people=MemoryPeople(known=[]),
    )
