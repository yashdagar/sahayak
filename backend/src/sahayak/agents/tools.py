import json
from collections.abc import Iterable
from enum import StrEnum
from typing import Annotated, Any, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, model_validator

from sahayak.agents.normalise import contains_aadhaar

Scalar = str | int | float | bool
About = Annotated[str, Field(pattern=r"^(subject|household|member:\S.*)$")]
Text = Annotated[str, Field(min_length=1, max_length=400)]


class Tool(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: ClassVar[str]


class RecordFacts(Tool):
    name = "record_facts"
    tool: Literal["record_facts"]
    about: About
    facts: dict[str, Scalar] = Field(default_factory=dict)
    unknown: list[str] = Field(default_factory=list)


class Confirm(Tool):
    name = "confirm"
    tool: Literal["confirm"]
    answer: Literal["yes", "no"]
    corrections: dict[str, Scalar] = Field(default_factory=dict)


class PickPerson(Tool):
    name = "pick_person"
    tool: Literal["pick_person"]
    name_said: Text | None = Field(default=None, alias="name")
    relation: Text | None = None
    ordinal: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def says_who(self) -> Self:
        if self.name_said is None and self.relation is None and self.ordinal is None:
            raise ValueError("give name, relation or ordinal")
        return self


class AddMember(Tool):
    name = "add_member"
    tool: Literal["add_member"]
    member_name: Text = Field(alias="name")
    relation_to_head: Text


class ChooseScheme(Tool):
    name = "choose_scheme"
    tool: Literal["choose_scheme"]
    scheme_id: Text | None = None
    ordinal: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def exactly_one(self) -> Self:
        if (self.scheme_id is None) == (self.ordinal is None):
            raise ValueError("give exactly one of scheme_id or ordinal")
        return self


class SetField(Tool):
    name = "set_field"
    tool: Literal["set_field"]
    field: Text
    value: Scalar


class DocStatus(Tool):
    name = "doc_status"
    tool: Literal["doc_status"]
    kind: Text
    status: Literal["not_available", "later", "lost"]


class SwitchIntent(Tool):
    name = "switch_intent"
    tool: Literal["switch_intent"]
    intent: Literal[
        "track",
        "complain",
        "apply",
        "help",
        "pause",
        "resume",
        "repeat",
        "undo",
        "identity",
        "cancel",
        "delete_data",
        "switch_person",
    ]
    scheme_focus: list[Text] = Field(default_factory=list, max_length=4)


class AnswerAboutScheme(Tool):
    name = "answer_about_scheme"
    tool: Literal["answer_about_scheme"]
    scheme_id: Text
    question: Text
    topic: Literal[
        "eligibility", "which_better", "both", "benefit", "documents", "office", "other"
    ] = "other"


class DraftGrievance(Tool):
    name = "draft_grievance"
    tool: Literal["draft_grievance"]
    issue_hi: Text


class Say(Tool):
    name = "say"
    tool: Literal["say"]
    text_hi: Text
    text_en: Text | None = None
    purpose: Literal["clarify", "reassure", "redirect", "greet", "refuse"]


class NoAnswer(Tool):
    name = "no_answer"
    tool: Literal["no_answer"]


ToolCall = Annotated[
    RecordFacts
    | Confirm
    | PickPerson
    | AddMember
    | ChooseScheme
    | SetField
    | DocStatus
    | SwitchIntent
    | AnswerAboutScheme
    | DraftGrievance
    | Say
    | NoAnswer,
    Field(discriminator="tool"),
]
TOOL_CALL: TypeAdapter[ToolCall] = TypeAdapter(ToolCall)
ALL_TOOLS: tuple[type[Tool], ...] = (
    RecordFacts,
    Confirm,
    PickPerson,
    AddMember,
    ChooseScheme,
    SetField,
    DocStatus,
    SwitchIntent,
    AnswerAboutScheme,
    DraftGrievance,
    Say,
    NoAnswer,
)


class Rejection(StrEnum):
    unsafe_output = "unsafe_output"
    invalid_json = "invalid_json"
    invalid_arguments = "invalid_arguments"
    not_allowed = "not_allowed"
    not_in_catalog = "not_in_catalog"


class ToolCallRejected(ValueError):
    def __init__(self, reason: Rejection, problems: list[str], tool: str | None = None) -> None:
        super().__init__("; ".join(problems))
        self.reason = reason
        self.problems = problems
        self.tool = tool


# Only cost tokens: the model reads field names, and the server still enforces lengths.
SCHEMA_NOISE = frozenset({"title", "default", "minLength", "maxLength"})


def _untitled(node: Any) -> Any:
    if isinstance(node, dict):
        return {k: _untitled(v) for k, v in node.items() if k not in SCHEMA_NOISE}
    if isinstance(node, list):
        return [_untitled(v) for v in node]
    return node


def tool_schema(allowed: Iterable[type[Tool]]) -> dict[str, object]:
    schemas: list[dict[str, Any]] = [
        _untitled(tool.model_json_schema(by_alias=True)) for tool in allowed
    ]
    if len(schemas) == 1:
        return schemas[0]
    return {"anyOf": schemas}


def parse_tool_call(raw: str, allowed: Iterable[type[Tool]]) -> Tool:
    if contains_aadhaar(raw):
        raise ToolCallRejected(Rejection.unsafe_output, ["The reply contained a 12-digit number."])
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ToolCallRejected(Rejection.invalid_json, [f"Not valid JSON: {exc.msg}."]) from None
    try:
        call: Tool = TOOL_CALL.validate_python(data)
    except ValidationError as exc:
        problems = [
            f"{'.'.join(str(p) for p in err['loc']) or 'reply'}: {err['msg']}"
            for err in exc.errors(include_input=False, include_url=False)
        ]
        raise ToolCallRejected(Rejection.invalid_arguments, problems) from None
    names = sorted(tool.name for tool in allowed)
    if call.name not in names:
        raise ToolCallRejected(
            Rejection.not_allowed,
            [f"Tool {call.name} is not allowed here. Use one of: {', '.join(names)}."],
            tool=call.name,
        )
    return call
