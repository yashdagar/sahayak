from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import ClassVar

from sahayak.agents.context import TurnContext


@dataclass(frozen=True)
class Transition:
    to: str | None = None
    continue_now: bool = False
    reason: str = ""
    data: dict[str, object] = field(default_factory=dict)

    @classmethod
    def stay(cls, reason: str = "") -> "Transition":
        return cls(to=None, reason=reason)

    @classmethod
    def go(cls, to: str, reason: str = "", *, now: bool = True) -> "Transition":
        return cls(to=to, continue_now=now, reason=reason)

    @classmethod
    def wait_for_user(cls, to: str, reason: str = "") -> "Transition":
        return cls(to=to, continue_now=False, reason=reason)


class AgentState(ABC):
    name: ClassVar[str]
    description: ClassVar[str] = ""

    async def on_enter(self, ctx: TurnContext) -> None:
        return None

    @abstractmethod
    async def handle(self, ctx: TurnContext) -> Transition: ...

    async def on_exit(self, ctx: TurnContext) -> None:
        return None


class UnknownState(KeyError):
    pass


class StateRegistry:
    def __init__(self) -> None:
        self._states: dict[str, AgentState] = {}

    def register(self, state: AgentState) -> AgentState:
        name = getattr(state, "name", "")
        if not isinstance(name, str) or not name.strip():
            raise TypeError(f"{type(state).__name__} must set a non-empty `name`.")
        if name in self._states:
            raise ValueError(f"State {state.name!r} is already registered.")
        self._states[state.name] = state
        return state

    def get(self, name: str) -> AgentState:
        try:
            return self._states[name]
        except KeyError:
            raise UnknownState(name) from None

    def __contains__(self, name: object) -> bool:
        return name in self._states

    @property
    def names(self) -> list[str]:
        return list(self._states)
