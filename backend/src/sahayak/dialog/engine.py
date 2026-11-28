from dataclasses import replace
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from sahayak.dialog.understanding import Asking, Command, DialogView, Extraction, Name, Reply
from sahayak.eligibility.engine import Profile, Status, closest_scheme, evaluate
from sahayak.eligibility.schemes import PROOF_DOCUMENTS
from sahayak.eligibility.schemes import Field as FactField

ASK_ORDER: tuple[FactField, ...] = (
    "gender",
    "marital_status",
    "age",
    "area",
    "annual_income",
    "other_pension",
    "owns_cultivable_land",
    "income_tax_payer",
    "government_employee",
)

YES_NO = ("हाँ या नहीं में बताइए।", "Please answer yes or no.")

QUESTIONS: dict[str, tuple[str, str, str, str]] = {
    "name": (
        "आपका नाम क्या है?",
        "What is your name?",
        "जैसे बोलिए: मेरा नाम कमला देवी है।",
        "For example: My name is Kamla Devi.",
    ),
    "gender": (
        "क्या आप महिला हैं या पुरुष?",
        "Are you a woman or a man?",
        "जैसे बोलिए: मैं महिला हूँ।",
        "For example: I am a woman.",
    ),
    "marital_status": ("क्या आपके पति अब नहीं रहे?", "Has your husband passed away?", *YES_NO),
    "age": (
        "आपकी उम्र कितनी है?",
        "How old are you?",
        "जैसे बोलिए: मेरी उम्र 64 साल है।",
        "For example: I am 64 years old.",
    ),
    "area": (
        "आप गाँव में रहते हैं या शहर में?",
        "Do you live in a village or a town?",
        "जैसे बोलिए: मैं गाँव में रहती हूँ।",
        "For example: I live in a village.",
    ),
    "annual_income": (
        "पूरे परिवार की कमाई कितनी है? महीने की या साल की, जो याद हो।",
        "How much does the whole family earn, per month or per year?",
        "जैसे बोलिए: महीने के 3000 रुपये।",
        "For example: 3000 rupees a month.",
    ),
    "other_pension": (
        "क्या आपको अभी कोई सरकारी पेंशन मिलती है?",
        "Do you get any government pension now?",
        *YES_NO,
    ),
    "owns_cultivable_land": (
        "क्या आपके अपने नाम पर खेती की ज़मीन है?",
        "Is there farm land in your own name?",
        *YES_NO,
    ),
    "income_tax_payer": (
        "क्या परिवार में कोई इनकम टैक्स भरता है?",
        "Does anyone in the family pay income tax?",
        *YES_NO,
    ),
    "government_employee": (
        "क्या परिवार में किसी की सरकारी नौकरी है?",
        "Does anyone in the family have a government job?",
        *YES_NO,
    ),
}

GREETING = (
    "नमस्ते! मैं सहायक हूँ। मैं देखूँगा कि आपको कौन सी सरकारी योजनाएँ मिल सकती हैं। शुरू करते हैं: आपका नाम क्या है?",
    "Namaste! I am Sahayak. I will find the government schemes you can get. "
    "Let us begin: what is your name?",
)

NAME_AGAIN = (
    "माफ़ कीजिए। अपना नाम फिर से धीरे-धीरे बताइए।",
    "Sorry. Please say your name again, slowly.",
)
NAME_SPELL = (
    "माफ़ कीजिए। अपना नाम एक-एक अक्षर करके बोलिए, जैसे क, म, ला। या नीचे लिख दीजिए।",
    "Sorry. Please spell your name one letter at a time, like K, A, M, L, A. Or type it below.",
)


class Phase(StrEnum):
    asking = "asking"
    readback = "readback"
    paused = "paused"
    done = "done"
    cancelled = "cancelled"


class Kind(StrEnum):
    greeting = "greeting"
    question = "question"
    readback = "readback"
    clarify = "clarify"
    result = "result"
    paused = "paused"
    cancelled = "cancelled"
    finished = "finished"


class DialogState(BaseModel):
    phase: Phase = Phase.asking
    profile: Profile = Field(default_factory=Profile)
    pending: dict[str, Any] = Field(default_factory=dict)
    unknown: list[str] = Field(default_factory=list)
    asking: str | None = None
    name: Name | None = None
    name_tries: int = 0
    misses: int = 0
    paused_from: Phase | None = None
    last_hi: str = ""
    last_en: str = ""


class Event(BaseModel):
    type: str
    payload: dict[str, Any]


def rupees(value: int) -> str:
    digits = str(value)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail])


def describe(name: str, value: object, female: bool) -> tuple[str, str]:
    live = "रहती हैं" if female else "रहते हैं"
    match name, value:
        case "name", {"hi": str(hi), "en": str(en)}:
            return f"आपका नाम {hi} है", f"your name is {en}"
        case "age", int(age):
            return f"आपकी उम्र {age} साल है", f"you are {age} years old"
        case "gender", "female":
            return "आप महिला हैं", "you are a woman"
        case "gender", _:
            return "आप पुरुष हैं", "you are a man"
        case "marital_status", "widow":
            return "आपके पति अब नहीं रहे", "your husband has passed away"
        case "marital_status", "widower":
            return "आपकी पत्नी अब नहीं रहीं", "your wife has passed away"
        case "marital_status", "married":
            return "आप शादीशुदा हैं", "you are married"
        case "marital_status", _:
            return "आपकी शादी नहीं हुई है", "you are not married"
        case "area", "rural":
            return f"आप गाँव में {live}", "you live in a village"
        case "area", _:
            return f"आप शहर में {live}", "you live in a town"
        case "annual_income", 0:
            return "परिवार की कोई कमाई नहीं है", "the family has no income"
        case "annual_income", int(income):
            amount = rupees(income)
            return (
                f"परिवार की सालाना कमाई लगभग {amount} रुपये है",
                f"the family earns about Rs {amount} a year",
            )
        case "other_pension", True:
            return "आपको पहले से सरकारी पेंशन मिलती है", "you already get a government pension"
        case "other_pension", _:
            return "आपको कोई सरकारी पेंशन नहीं मिलती", "you get no government pension"
        case "owns_cultivable_land", True:
            return "आपके नाम पर खेती की ज़मीन है", "there is farm land in your name"
        case "owns_cultivable_land", _:
            return "आपके नाम पर खेती की ज़मीन नहीं है", "there is no farm land in your name"
        case "income_tax_payer", True:
            return "परिवार में कोई इनकम टैक्स भरता है", "someone in the family pays income tax"
        case "income_tax_payer", _:
            return "परिवार में कोई इनकम टैक्स नहीं भरता", "nobody in the family pays income tax"
        case "government_employee", True:
            return (
                "परिवार में किसी की सरकारी नौकरी है",
                "someone in the family has a government job",
            )
        case _:
            return (
                "परिवार में किसी की सरकारी नौकरी नहीं है",
                "nobody in the family has a government job",
            )


def join(parts: list[str], word: str) -> str:
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + f" {word} " + parts[-1]


class Turn:
    def __init__(self, state: DialogState) -> None:
        self.state = state.model_copy(deep=True)
        self.events: list[Event] = []

    def say(self, kind: Kind, hi: str, en: str, **extra: Any) -> None:
        if kind not in {Kind.paused, Kind.cancelled, Kind.finished}:
            self.state.last_hi, self.state.last_en = hi, en
        self.events.append(
            Event(
                type="agent.speaking",
                payload={"kind": kind, "hi": hi, "en": en, "phase": self.state.phase, **extra},
            )
        )

    def profile_changed(self) -> None:
        self.events.append(
            Event(
                type="profile.updated",
                payload={
                    "profile": profile_out(self.state),
                    "pending": pending_out(self.state),
                    "unknown": self.state.unknown,
                },
            )
        )

    @property
    def female(self) -> bool:
        gender = self.state.pending.get("gender") or self.state.profile.gender
        return gender == "female"

    def needed(self) -> list[FactField]:
        results = evaluate(self.state.profile)
        missing = {m.field for r in results if r.status != Status.not_eligible for m in r.missing}
        return [f for f in ASK_ORDER if f in missing and f not in self.state.unknown]

    def ask(self, name: str, prefix: tuple[str, str] | None = None) -> None:
        hi, en, _, _ = QUESTIONS[name]
        self.state.phase = Phase.asking
        self.state.asking = name
        self.state.misses = 0
        if prefix:
            hi, en = f"{prefix[0]} {hi}", f"{prefix[1]} {en}"
        self.say(Kind.question, hi, en, field=name)

    def ask_next(self, prefix: tuple[str, str] | None = None) -> None:
        if self.state.name is None:
            self.ask("name", prefix)
            return
        fields = self.needed()
        if fields:
            self.ask(fields[0], prefix)
        else:
            self.finish(prefix)

    def take(
        self, facts: dict[FactField, object], name: Name | None = None, *, replace: bool = False
    ) -> None:
        if replace:
            self.state.pending = {}
        if name is not None:
            rest = {k: v for k, v in self.state.pending.items() if k != "name"}
            self.state.pending = {"name": {"hi": name.hi, "en": name.en}, **rest}
        for key, value in facts.items():
            self.state.pending[key] = value
        self.state.phase = Phase.readback
        self.state.misses = 0
        lines = [describe(k, v, self.female) for k, v in self.state.pending.items()]
        hi = "मैंने समझा: " + join([h for h, _ in lines], "और") + "। क्या यह सही है?"
        en = "I understood: " + join([e for _, e in lines], "and") + ". Is that right?"
        self.say(Kind.readback, hi, en, facts=self.state.pending)
        self.profile_changed()

    def commit(self) -> None:
        name = self.state.pending.pop("name", None)
        if isinstance(name, dict):
            self.state.name = Name(hi=name["hi"], en=name["en"])
            self.state.name_tries = 0
        merged = self.state.profile.model_dump() | self.state.pending
        self.state.profile = Profile.model_validate(merged)
        self.state.unknown = [u for u in self.state.unknown if u not in self.state.pending]
        self.state.pending = {}
        self.profile_changed()

    def reject(self) -> None:
        first = next(iter(self.state.pending), None)
        self.state.pending = {}
        self.profile_changed()
        if first == "name":
            self.state.name_tries += 1
            self.ask("name", NAME_SPELL if self.state.name_tries >= 2 else NAME_AGAIN)
            return
        prefix = ("माफ़ कीजिए। सही जानकारी फिर से बताइए।", "Sorry. Please tell me again.")
        if first is None:
            self.ask_next(prefix)
        else:
            self.ask(first, prefix)

    def clarify(self) -> None:
        self.state.misses += 1
        if self.state.phase == Phase.readback:
            self.say(Kind.clarify, "हाँ या नहीं में बताइए: क्या यह सही है?", "Please say yes or no.")
            return
        name = self.state.asking
        sorry = ("माफ़ कीजिए, मैं समझ नहीं पाया।", "Sorry, I did not understand.")
        if name is None:
            self.say(
                Kind.clarify,
                f"{sorry[0]} अपनी उम्र, परिवार या कमाई के बारे में बताइए।",
                f"{sorry[1]} Tell me about your age, family or income.",
            )
            return
        hi, en, hint_hi, hint_en = QUESTIONS[name]
        if self.state.misses >= 2:
            hi, en = f"{hi} {hint_hi}", f"{en} {hint_en}"
        self.say(Kind.clarify, f"{sorry[0]} {hi}", f"{sorry[1]} {en}", field=name)

    def note_unknown(self, names: set[FactField]) -> None:
        ordered = [n for n in ASK_ORDER if n in names]
        for name in ordered:
            if name not in self.state.unknown:
                self.state.unknown.append(name)
        self.profile_changed()
        docs_hi = join([PROOF_DOCUMENTS[n][1] for n in ordered], "और")
        docs_en = join([PROOF_DOCUMENTS[n][0] for n in ordered], "and")
        self.ask_next(
            (
                f"कोई बात नहीं। {docs_hi} से यह पता चल जाएगा।",
                f"No problem. The {docs_en} will settle it.",
            )
        )

    def finish(self, prefix: tuple[str, str] | None = None) -> None:
        results = evaluate(self.state.profile)
        closest = closest_scheme(results)
        self.state.phase = Phase.done
        self.state.asking = None
        self.events.append(
            Event(
                type="eligibility.result",
                payload={
                    "results": [r.model_dump(mode="json") for r in results],
                    "closest_scheme_id": closest.scheme_id if closest else None,
                },
            )
        )
        eligible = [r for r in results if r.status == Status.eligible]
        needs_proof = [r for r in results if r.status == Status.missing_proof]
        hi_parts: list[str] = [prefix[0]] if prefix else []
        en_parts: list[str] = [prefix[1]] if prefix else []
        if eligible:
            hi_parts.append(f"आप {join([r.name_hi for r in eligible], 'और')} के लिए योग्य हैं।")
            en_parts.append(f"You qualify for {join([r.name_en for r in eligible], 'and')}.")
            if any(r.choose_one_of for r in eligible):
                hi_parts.append("दोनों पेंशन में से एक ही मिल सकती है, आप चुन लीजिए।")
                en_parts.append("Only one of the two pensions can be paid, so choose one.")
        for r in needs_proof:
            docs_hi = join([m.document_hi for m in r.missing], "और")
            docs_en = join([m.document_en for m in r.missing], "and")
            hi_parts.append(f"{r.name_hi} के लिए {docs_hi} चाहिए।")
            en_parts.append(f"For {r.name_en} we need the {docs_en}.")
        if not eligible and not needs_proof:
            hi_parts.append("अभी आप इन योजनाओं के लिए योग्य नहीं हैं।")
            en_parts.append("You do not qualify for these schemes right now.")
            if closest and closest.failed:
                hi_parts.append(f"{closest.name_hi}: {closest.failed[0].hi}।")
                en_parts.append(f"{closest.name_en}: {closest.failed[0].en}.")
        self.say(Kind.result, " ".join(hi_parts), " ".join(en_parts))


def profile_out(state: DialogState) -> dict[str, Any]:
    out = state.profile.model_dump(mode="json", exclude_none=True)
    if state.name is not None:
        out = {"name": {"hi": state.name.hi, "en": state.name.en}, **out}
    return out


def pending_out(state: DialogState) -> dict[str, Any]:
    return dict(state.pending)


def start() -> tuple[DialogState, list[Event]]:
    turn = Turn(DialogState(asking="name"))
    turn.say(Kind.greeting, *GREETING, field="name")
    return turn.state, turn.events


def _expecting(state: DialogState) -> Asking | None:
    phase = state.paused_from if state.phase == Phase.paused else state.phase
    if phase != Phase.asking:
        return None
    if state.asking == "name":
        return "name"
    return next((f for f in ASK_ORDER if f == state.asking), None)


def view(state: DialogState) -> DialogView:
    phase = state.paused_from if state.phase == Phase.paused and state.paused_from else state.phase
    return DialogView(
        phase=phase,
        expecting=_expecting(state),
        profile=profile_out(state),
        pending=pending_out(state),
        unknown=list(state.unknown),
        last_question_hi=state.last_hi,
        last_question_en=state.last_en,
    )


def step(state: DialogState, x: Extraction) -> tuple[DialogState, list[Event]]:
    turn = Turn(state)
    s = turn.state

    if s.phase in {Phase.done, Phase.cancelled}:
        turn.say(
            Kind.finished,
            "यह बातचीत पूरी हो चुकी है। नई बातचीत शुरू कीजिए।",
            "This conversation is finished. Start a new one.",
        )
        return turn.state, turn.events

    x = _without_confirmed(s, x)
    resumed = s.phase == Phase.paused
    if resumed:
        s.phase = s.paused_from or Phase.asking
        s.paused_from = None

    if x.command == Command.cancel:
        s.phase = Phase.cancelled
        turn.say(
            Kind.cancelled,
            "ठीक है, हमने यहीं रोक दिया। जब चाहें फिर से शुरू कीजिए।",
            "All right, we stopped here. Start again whenever you like.",
        )
        return turn.state, turn.events
    if x.command == Command.pause:
        s.paused_from = s.phase
        s.phase = Phase.paused
        turn.say(
            Kind.paused,
            "ठीक है, मैं रुकता हूँ। आगे बढ़ने के लिए 'आगे' बोलिए।",
            "All right, I will wait. Say 'aage' to continue.",
        )
        return turn.state, turn.events
    nothing_new = not x.facts and not x.unknown and x.reply is None and x.name is None
    if x.command == Command.repeat or (resumed and nothing_new):
        turn.say(Kind.question, s.last_hi, s.last_en, field=s.asking)
        return turn.state, turn.events

    if s.phase == Phase.readback:
        _on_readback(turn, x)
    else:
        _on_answer(turn, x)
    return turn.state, turn.events


def _without_confirmed(state: DialogState, x: Extraction) -> Extraction:
    if x.reply is not None and x.command in {Command.cancel, Command.pause}:
        x = replace(x, command=None)
    confirmed = state.profile.model_dump(mode="json")
    facts = {k: v for k, v in x.facts.items() if confirmed.get(k) != v or k in state.pending}
    name = None if x.name == state.name and "name" not in state.pending else x.name
    return replace(x, facts=facts, name=name)


def _on_readback(turn: Turn, x: Extraction) -> None:
    said = bool(x.facts) or x.name is not None
    if x.reply == Reply.yes:
        turn.commit()
        if said:
            turn.take(x.facts, x.name)
        else:
            turn.ask_next()
    elif x.reply == Reply.no:
        if said:
            turn.take(x.facts, x.name)
        else:
            turn.reject()
    elif said:
        turn.take(x.facts, x.name)
    else:
        turn.clarify()


def _on_answer(turn: Turn, x: Extraction) -> None:
    if x.unknown:
        turn.note_unknown(x.unknown)
    elif x.facts or x.name is not None:
        turn.take(x.facts, x.name, replace=True)
    else:
        turn.clarify()
