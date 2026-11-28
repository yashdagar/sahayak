import json
import logging
from enum import StrEnum
from typing import cast, get_args

from pydantic import ValidationError

from sahayak.agents.llm import LanguageModel, LanguageModelUnavailable, Message
from sahayak.agents.normalise import mask_aadhaar
from sahayak.dialog.understanding import (
    Command,
    DialogView,
    Extraction,
    Name,
    Reply,
    UnderstandingUnavailable,
)
from sahayak.eligibility.engine import Gender, MaritalStatus, Profile
from sahayak.eligibility.schemes import Area, Field

logger = logging.getLogger("sahayak.understanding")

FIELDS: tuple[Field, ...] = get_args(Field)
MAX_NAME = 80

FACT_SCHEMA: dict[str, object] = {
    "age": {"type": "integer", "minimum": 0, "maximum": 125},
    "gender": {"type": "string", "enum": [g.value for g in Gender]},
    "marital_status": {"type": "string", "enum": [m.value for m in MaritalStatus]},
    "area": {"type": "string", "enum": [a.value for a in Area]},
    "annual_income": {"type": "integer", "minimum": 0},
    "owns_cultivable_land": {"type": "boolean"},
    "other_pension": {"type": "boolean"},
    "income_tax_payer": {"type": "boolean"},
    "government_employee": {"type": "boolean"},
}

SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "facts": {"type": "object", "properties": FACT_SCHEMA},
        "name": {
            "type": "object",
            "properties": {
                "hi": {"type": "string", "description": "The name in Devanagari."},
                "en": {"type": "string", "description": "The same name in Latin letters."},
            },
            "required": ["hi", "en"],
        },
        "unknown": {"type": "array", "items": {"type": "string", "enum": list(FIELDS)}},
        "reply": {"type": "string", "enum": [r.value for r in Reply]},
        "command": {"type": "string", "enum": [c.value for c in Command]},
    },
}

RULES = """You are the listening part of Sahayak, a voice helper for welfare schemes in Uttar
Pradesh. The person speaks Hindi, Hinglish, Awadhi, Bhojpuri or English, usually through
speech-to-text, so expect spelling mistakes. Turn what they just said into JSON. Never answer
them and never decide eligibility; only report what they said.

Rules:
- Report only what the person said in this message. Leave out anything they did not say, and never
  repeat what is already confirmed.
- Never guess a fact from a name: "Kamla Devi" alone does not tell you gender or marital status.
- Hindi number words are numbers: "chausath" or "चौंसठ" is 64, "pachpan" is 55, "dhai hazaar" is
  2500.
- "annual_income" is the whole family's yearly income in rupees. Multiply a monthly amount by 12.
  "Koi kamai nahi" is 0.
- "marital_status": "widow" for a woman whose husband died, "widower" for a man whose wife died.
  A woman saying her husband died also tells you gender "female".
- "area": "rural" for a village (gaon, gram), "urban" for a town or city (shahar, kasba).
- "unknown" lists the facts the person says they do not know ("pata nahi", "yaad nahi").
- "reply" is "yes" or "no" when they answer a yes or no question, or confirm or reject what was read
  back ("haan", "ji", "sahi hai", "nahi", "galat").
- "command" only when they clearly ask for it: "pause" for "ruko" or "ek minute", "resume" for
  "aage" or "chalo", "cancel" for "band karo" or "rehne do", "repeat" for "phir se bolo" or "kya
  kaha". "Nahi", "galat" or "sahi nahi" is a "no" reply, never a command.
- "name" only when they tell their own name. Give it in Devanagari ("hi") and Latin letters ("en"),
  without honorifics like ji, shri or smt. Keep every part of the name itself: "Devi", "Kumari",
  "Singh" and "Prasad" are part of the name. When they spell it letter by letter ("क म ला", "K A M L
  A"), join the letters into the name.
- A correction in the same breath ("nahi, 62 saal") is a "no" plus the corrected fact.
- "[aadhaar]" marks a number that was hidden on purpose. Ignore it."""


def context(view: DialogView) -> str:
    lines = [f"Phase: {view.phase}."]
    if view.last_question_en:
        lines.append(f"Sahayak just said: {view.last_question_hi} ({view.last_question_en})")
    if view.expecting:
        lines.append(f"It is asking for: {view.expecting}.")
    if view.pending:
        lines.append(
            "It read these back and is waiting for yes or no: "
            + json.dumps(view.pending, ensure_ascii=False)
        )
    if view.profile:
        lines.append("Already confirmed: " + json.dumps(view.profile, ensure_ascii=False))
    return "\n".join(lines)


def parse(raw: str) -> Extraction:
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("understanding.bad_json")
        return Extraction()
    if not isinstance(data, dict):
        return Extraction()
    unknown = data.get("unknown")
    return Extraction(
        facts=_facts(data.get("facts")),
        unknown={f for f in unknown if f in FIELDS} if isinstance(unknown, list) else set(),
        reply=_reply(data.get("reply")),
        command=_command(data.get("command")),
        name=_name(data.get("name")),
    )


def _facts(raw: object) -> dict[Field, object]:
    if not isinstance(raw, dict):
        return {}
    facts: dict[Field, object] = {}
    for key, value in raw.items():
        if key not in FIELDS or value is None:
            continue
        try:
            checked = getattr(Profile.model_validate({key: value}), key)
        except ValidationError:
            continue
        facts[cast(Field, key)] = checked.value if isinstance(checked, StrEnum) else checked
    return facts


def _reply(raw: object) -> Reply | None:
    return Reply(raw) if isinstance(raw, str) and raw in set(Reply) else None


def _command(raw: object) -> Command | None:
    return Command(raw) if isinstance(raw, str) and raw in set(Command) else None


def _name(raw: object) -> Name | None:
    if not isinstance(raw, dict):
        return None
    hi, en = raw.get("hi"), raw.get("en")
    if not isinstance(hi, str) or not isinstance(en, str):
        return None
    hi, en = hi.strip()[:MAX_NAME], en.strip()[:MAX_NAME]
    if not hi or not en or any(ch.isdigit() for ch in hi + en):
        return None
    return Name(hi=hi, en=en)


class ModelUnderstander:
    def __init__(self, model: LanguageModel) -> None:
        self.model = model

    async def understand(self, text: str, view: DialogView) -> Extraction:
        messages = [
            Message(role="system", content=RULES),
            Message(role="system", content=context(view)),
            Message(role="user", content=mask_aadhaar(text)),
        ]
        try:
            raw = await self.model.complete(messages, json_schema=SCHEMA)
        except LanguageModelUnavailable as exc:
            raise UnderstandingUnavailable(
                str(exc), retry_after=getattr(exc, "retry_after", None)
            ) from exc
        return parse(raw)
