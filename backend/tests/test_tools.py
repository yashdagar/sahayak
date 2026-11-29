import json

import pytest

from sahayak.agents.tools import (
    ALL_TOOLS,
    Confirm,
    RecordFacts,
    Rejection,
    Say,
    SwitchIntent,
    Tool,
    ToolCallRejected,
    parse_tool_call,
    tool_schema,
)
from tests.scripted import tool_call

VALID: dict[str, dict[str, object]] = {
    "record_facts": {"about": "subject", "facts": {"age": 64}, "unknown": ["annual_income"]},
    "confirm": {"answer": "no", "corrections": {"age": 62}},
    "pick_person": {"relation": "maa"},
    "add_member": {"name": "Ramesh", "relation_to_head": "son"},
    "choose_scheme": {"ordinal": 0},
    "set_field": {"field": "mobile", "value": "9876543210"},
    "doc_status": {"kind": "income_certificate", "status": "not_available"},
    "switch_intent": {"intent": "track"},
    "answer_about_scheme": {"scheme_id": "up_old_age_pension", "question": "kitni milti hai"},
    "draft_grievance": {"issue_hi": "Pension ka paisa nahi aaya."},
    "say": {"text_hi": "Kya aap dobara bata sakte hain?", "purpose": "clarify"},
    "no_answer": {},
}


def test_the_contract_has_the_twelve_tools_of_the_design() -> None:
    assert sorted(t.name for t in ALL_TOOLS) == sorted(VALID)


@pytest.mark.parametrize("tool", ALL_TOOLS, ids=lambda t: t.name)
def test_each_tool_accepts_its_documented_arguments(tool: type[Tool]) -> None:
    call = parse_tool_call(tool_call(tool.name, **VALID[tool.name]), ALL_TOOLS)

    assert type(call) is tool


def test_a_tool_outside_the_allowed_list_is_rejected() -> None:
    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(tool_call("switch_intent", intent="cancel"), (Confirm, Say))

    assert rejected.value.reason is Rejection.not_allowed
    assert rejected.value.tool == "switch_intent"


def test_text_that_is_not_json_is_rejected() -> None:
    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call("haan ji, confirm yes", ALL_TOOLS)

    assert rejected.value.reason is Rejection.invalid_json


@pytest.mark.parametrize(
    "data",
    [
        {"tool": "confirm", "answer": "maybe"},
        {"tool": "confirm", "answer": "yes", "extra": 1},
        {"tool": "record_facts", "about": "neighbour", "facts": {}},
        {"tool": "choose_scheme", "scheme_id": "up_ration_card", "ordinal": 1},
        {"tool": "pick_person"},
        {"tool": "submit_form"},
        {"answer": "yes"},
    ],
)
def test_arguments_that_break_the_schema_are_rejected(data: dict[str, object]) -> None:
    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(json.dumps(data), ALL_TOOLS)

    assert rejected.value.reason is Rejection.invalid_arguments


def test_a_rejection_never_echoes_the_rejected_value() -> None:
    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(tool_call("say", text_hi="x" * 500, purpose="clarify"), ALL_TOOLS)

    assert "xxxx" not in " ".join(rejected.value.problems)


def test_a_reply_with_a_twelve_digit_number_is_rejected_as_unsafe() -> None:
    raw = tool_call("record_facts", about="subject", facts={"aadhaar": "1234 5678 9012"})

    with pytest.raises(ToolCallRejected) as rejected:
        parse_tool_call(raw, ALL_TOOLS)

    assert rejected.value.reason is Rejection.unsafe_output
    assert "1234" not in " ".join(rejected.value.problems)


def test_the_schema_offers_only_the_allowed_tools() -> None:
    schema = json.dumps(tool_schema((RecordFacts, Confirm, Say)))

    assert '"record_facts"' in schema
    assert '"confirm"' in schema
    assert '"say"' in schema
    assert '"switch_intent"' not in schema


def test_a_single_allowed_tool_is_its_own_schema() -> None:
    schema = tool_schema((SwitchIntent,))
    assert "anyOf" not in schema
    assert '"switch_intent"' in json.dumps(schema)


def test_the_schema_carries_no_titles() -> None:
    assert '"title"' not in json.dumps(tool_schema(ALL_TOOLS))
