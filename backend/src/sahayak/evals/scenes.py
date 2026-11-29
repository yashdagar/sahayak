from dataclasses import dataclass, field

from sahayak.agents.tools import (
    ALL_TOOLS,
    AddMember,
    AnswerAboutScheme,
    ChooseScheme,
    Confirm,
    DocStatus,
    PickPerson,
    RecordFacts,
    Say,
    SwitchIntent,
    Tool,
)


@dataclass(frozen=True)
class Scene:
    card: str
    tools: tuple[type[Tool], ...]
    expects: str
    subject: str = "Kamla Devi"
    relation: str = "self"
    facts: dict[str, object] = field(default_factory=dict)


INTAKE_CARD = """You asked the user: "{asking}". They are answering with facts about themselves
or their household. Use record_facts with the catalog keys and the right about
(subject, household, or member:<name>). If they say they do not know or have none,
put the key in unknown. One fact said in this message is one fact recorded; never guess."""

READBACK_CARD = """You read back: "{asking}". The user is confirming or correcting.
Use confirm(yes) only when the user clearly says yes. New information goes through
record_facts, even when it comes with a yes.
haan / sahi / theek -> confirm(answer="yes"). nahi / galat -> confirm(answer="no").
corrections are only for the keys being read back, with a value the user said in THIS message."""

SCHEME_CARD = """You listed the schemes the user may get: "{asking}". They are choosing one,
or asking about them. A choice is choose_scheme with the scheme_id or the ordinal (0 is the first).
A question about the schemes is answer_about_scheme."""

CONFIRM_SCHEME_CARD = """You asked: "{asking}". Yes or no to filling in this scheme's form.
A question about the scheme is answer_about_scheme."""

DOCS_CARD = """You asked about a paper they need: "{asking}".
If they have it, say so with confirm(yes). If they do not have it, it is lost, or they will
bring it later, use doc_status with the kind and not_available, lost or later."""

PEOPLE_CARD = """You asked who the application is for: "{asking}". Use pick_person with the name,
relation or ordinal they said, add_member for someone new, or switch_intent."""

OPEN_CARD = """You asked what they need: "{asking}".
If they name a scheme or say they want to apply, use switch_intent(apply) with scheme_focus.
Questions about schemes are answer_about_scheme. Anything else is say."""

SCENES: dict[str, Scene] = {
    "intake.ask": Scene(INTAKE_CARD, (RecordFacts, SwitchIntent, AnswerAboutScheme, Say), "open"),
    "intake.readback": Scene(
        READBACK_CARD, (Confirm, RecordFacts, SwitchIntent, AnswerAboutScheme, Say), "yes_no"
    ),
    "scheme.choose": Scene(
        SCHEME_CARD, (ChooseScheme, AnswerAboutScheme, SwitchIntent, Say), "choice"
    ),
    "scheme.confirm": Scene(
        CONFIRM_SCHEME_CARD, (Confirm, AnswerAboutScheme, SwitchIntent, Say), "yes_no"
    ),
    "docs.ask": Scene(
        DOCS_CARD, (Confirm, DocStatus, SwitchIntent, AnswerAboutScheme, Say), "yes_no"
    ),
    "subject.choose": Scene(PEOPLE_CARD, (PickPerson, AddMember, SwitchIntent, Say), "choice"),
    "welcome.open": Scene(OPEN_CARD, (SwitchIntent, RecordFacts, AnswerAboutScheme, Say), "open"),
}

TOOL_BY_NAME: dict[str, type[Tool]] = {tool.name: tool for tool in ALL_TOOLS}
