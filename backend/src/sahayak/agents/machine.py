from dataclasses import dataclass

from sahayak.agents.context import TurnContext
from sahayak.agents.states import StateRegistry, Transition


class TooManyHops(RuntimeError):
    pass


@dataclass(frozen=True)
class TurnResult:
    state: str
    trail: list[str]


class StateMachine:
    def __init__(self, registry: StateRegistry, initial: str, max_hops: int = 8) -> None:
        registry.get(initial)
        self.registry = registry
        self.initial = initial
        self.max_hops = max_hops

    async def run(self, current: str | None, ctx: TurnContext) -> TurnResult:
        name = current or self.initial
        state = self.registry.get(name)
        if current is None:
            await state.on_enter(ctx)
        for _ in range(self.max_hops):
            ctx.trail.append(name)
            transition: Transition = await state.handle(ctx)
            ctx.emit("agent.transition", state=name, to=transition.to, reason=transition.reason)
            if transition.to is None or transition.to == name:
                return TurnResult(state=name, trail=list(ctx.trail))
            nxt = self.registry.get(transition.to)
            await state.on_exit(ctx)
            await nxt.on_enter(ctx)
            name, state = transition.to, nxt
            if not transition.continue_now:
                return TurnResult(state=name, trail=list(ctx.trail))
        raise TooManyHops(f"More than {self.max_hops} transitions in one turn: {ctx.trail}")
