import pytest

from sahayak.agents.tools import (
    ALL_TOOLS,
    Confirm,
    Rejection,
    Say,
    ToolCallRejected,
    parse_tool_call,
)
from tests.scripted import tool_call


def test_a_tool_outside_the_allowed_list_is_rejected() -> None:
    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(tool_call("switch_intent", intent="cancel"), (Confirm, Say))

    assert rejected.value.reason is Rejection.not_allowed
    assert rejected.value.tool == "switch_intent"


def test_a_reply_with_a_twelve_digit_number_is_rejected_as_unsafe() -> None:
    raw = tool_call("record_facts", about="subject", facts={"aadhaar": "1234 5678 9012"})

    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(raw, ALL_TOOLS)

    assert rejected.value.reason is Rejection.unsafe_output
    assert "1234" not in " ".join(rejected.value.problems)
