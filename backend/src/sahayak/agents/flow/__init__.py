"""The live conversation: from SUBJECT to SUBMIT, and the overlays."""

from sahayak.agents.flow import form, intake, overlays, plan, scheme, subject, submit, welcome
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
        *form.STATES,
        *submit.STATES,
        *overlays.states(registry),
    ):
        registry.register(state)
    return registry


def build_machine() -> StateMachine:
    return StateMachine(build_registry(), initial=INITIAL)
