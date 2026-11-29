"""The live conversation: SUBJECT, WELCOME, INTAKE, ELIG, SCHEME and PLAN states, and overlays."""

from sahayak.agents.flow import intake, overlays, plan, scheme, subject, welcome
from sahayak.agents.flow.result import Result
from sahayak.agents.machine import StateMachine
from sahayak.agents.states import StateRegistry

INITIAL = "subject.unknown"


def build_registry() -> StateRegistry:
    registry = StateRegistry()
    for state in (
        *subject.STATES,
        *welcome.STATES,
        *intake.STATES,
        Result(),
        *scheme.STATES,
        *plan.STATES,
        *overlays.states(registry),
    ):
        registry.register(state)
    return registry


def build_machine() -> StateMachine:
    return StateMachine(build_registry(), initial=INITIAL)
