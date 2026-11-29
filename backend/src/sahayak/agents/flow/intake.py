"""INTAKE.ASK and INTAKE.READBACK: code picks the question; the model only understands it."""

from typing import Any

from sahayak.agents.context import TurnContext
from sahayak.agents.facts import (
    NAME_KEYS,
    catalog_field,
    check_facts,
    known_unknowns,
    proof_of,
)
from sahayak.agents.flow.base import FlowState
from sahayak.agents.intake import candidates, next_questions, question_keys
from sahayak.agents.pipeline import Expects
from sahayak.agents.speech import cat, line, profile_changed
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, has, join_pairs, pair, rupees
from sahayak.agents.tools import (
    AnswerAboutScheme,
    Confirm,
    RecordFacts,
    Say,
    SwitchIntent,
    Tool,
)
from sahayak.eligibility.engine import catalog_key
from sahayak.forms.catalog.schema import FieldType

MAX_READBACK = 6
YES_NO_QUESTIONS = frozenset({"marital_status"})
HINTS = {
    "gender": (
        'aurat / mahila -> "female", aadmi / purush -> "male". A woman saying her husband died '
        'is "female". The speaker\'s own verb forms count: "rehti hoon", "karti hoon" -> "female"; '
        '"rehta hoon" -> "male". Never guess it from a name.'
    ),
    "marital_status": (
        'Husband died ("pati guzar gaye", "pati nahi rahe") -> "widow". '
        'As a yes/no question: haan -> "widow", nahi -> "married". '
        'A man whose wife died -> "widower". Husband left, not dead ("chhod ke chale gaye") '
        '-> "separated".'
    ),
    "area_type": 'gaon / gram -> "rural", shahar / kasba -> "urban".',
    "annual_income": "Whole family, rupees per YEAR.",
    "other_pension": (
        'haan -> true, nahi -> false. "Pehle milti thi, ab band hai" -> false (now wins).'
    ),
}


def expects_for(key: str) -> Expects:
    if key in YES_NO_QUESTIONS:
        return Expects.yes_no
    spec = catalog_field(key)
    match spec.type if spec else None:
        case FieldType.boolean:
            return Expects.yes_no
        case FieldType.number:
            return Expects.number
        case FieldType.choice:
            return Expects.choice
    return Expects.open


def field_spec(key: str) -> str:
    spec = catalog_field(key)
    if spec is None:
        return f"- {key}"
    text = f"- {key}: {spec.type.value}"
    if spec.choices:
        text += " (" + " | ".join(c.value for c in spec.choices) + ")"
    if key in HINTS:
        text += " " + HINTS[key]
    return text


def compact_specs(keys: list[str]) -> str:
    """One line for many fields: key (type or choices)."""
    parts = []
    for key in keys:
        spec = catalog_field(key)
        if spec is None:
            parts.append(key)
        elif spec.choices:
            parts.append(f"{key} ({'|'.join(c.value for c in spec.choices)})")
        else:
            parts.append(f"{key} ({spec.type.value})")
    return ", ".join(parts)


def thresholds(ctx: TurnContext, field: str) -> list[int]:
    found = {
        c.value
        for s in candidates(ctx.session.scheme_focus)
        for c in s.conditions
        if catalog_key(c.field) == field and isinstance(c.value, int) and c.op in ("gte", "lte")
    }
    return sorted(v for v in found if isinstance(v, int))


def asked_keys(ctx: TurnContext) -> list[str]:
    s = ctx.session
    return [s.asking, *s.asking_also] if s.asking else []


def ask_line(ctx: TurnContext, key: str, also: list[str] | None = None) -> Line:
    if also:
        together = "_".join([key, *also])
        if has(f"ask.{together}"):
            return line(ctx, f"ask.{together}")
        return cat(ask_line(ctx, key), *(ask_line(ctx, k) for k in also))
    if has(f"ask.{key}"):
        return line(ctx, f"ask.{key}")
    spec = catalog_field(key)
    label = (spec.label_hi, spec.label_en) if spec else (key, key)
    return pair("ask.generic", label=label)


def describe(ctx: TurnContext, key: str, value: Any) -> Line:
    s = ctx.session
    if key == "age":
        return line(ctx, "fact.age.approx" if key in s.approx else "fact.age", age=value)
    if key == "annual_income" and isinstance(value, int):
        if value == 0:
            return line(ctx, "fact.annual_income.zero")
        return line(
            ctx, "fact.annual_income", monthly=rupees(round(value / 12)), yearly=rupees(value)
        )
    if isinstance(value, bool):
        if has(f"fact.{key}.{str(value).lower()}"):
            return line(ctx, f"fact.{key}.{str(value).lower()}")
    elif has(f"fact.{key}.{value}"):
        return line(ctx, f"fact.{key}.{value}")
    spec = catalog_field(key)
    label = (spec.label_hi, spec.label_en) if spec else (key, key)
    shown: Line = (str(value), str(value))
    if isinstance(value, bool):
        shown = pair(f"value.{str(value).lower()}")
    elif spec is not None:
        choice = next((c for c in spec.choices if c.value == value), None)
        if choice is not None:
            shown = (choice.label_hi, choice.label_en)
    return pair("fact.generic", label=label, value=shown)


async def take(state: FlowState, call: RecordFacts, ctx: TurnContext, *, merge: bool) -> Transition:
    """Facts heard in any state go to pending, then to a readback. Confirmed values are ignored."""
    s = ctx.session
    if call.about.startswith("member:"):
        said = cat(line(ctx, "intake.other_person"), state.question_line(ctx))
        state.say(ctx, "clarify", said, field=state.question(ctx).field)
        return Transition.stay("someone else's fact")
    checked = check_facts(call.facts)
    facts = {
        k: v
        for k, v in checked.facts.items()
        if k not in NAME_KEYS and (s.confirmed.get(k) != v or k in s.pending)
    }
    unknown = [k for k in known_unknowns(call.unknown) if k not in s.confirmed and k not in facts]
    new_unknown = [k for k in unknown if k not in s.unknown]
    s.unknown += new_unknown
    if new_unknown:
        docs = join_pairs([p for k in new_unknown if (p := proof_of(k)) is not None])
        if docs[0]:
            ctx.scratch["prefix"] = line(ctx, "unknown.proof", docs=docs)
            ctx.scratch["named_unknown"] = new_unknown
    if merge and (facts or new_unknown):
        hold(ctx, facts, checked.approx)
        return await state.goto(ctx, "intake.readback", reason="facts heard mid-readback")
    if facts and answers_yes_no(state, ctx, facts):
        key, value = next(iter(facts.items()))
        s.confirmed[key] = value
        s.committed.append(key)
        s.unknown = [u for u in s.unknown if u != key]
        profile_changed(ctx)
        return await state.goto(ctx, "intake.ask", reason="yes/no answered")
    if facts:
        s.pending = facts
        s.approx = [k for k in s.approx if k in s.confirmed] + checked.approx
        s.which_wrong = False
        return await state.goto(ctx, "intake.readback", reason="facts heard")
    if new_unknown:
        profile_changed(ctx)
        return await state.goto(ctx, "intake.ask", reason="not known")
    return await state.miss(ctx, None)


def answers_yes_no(state: FlowState, ctx: TurnContext, facts: dict[str, Any]) -> bool:
    """A yes or no to a yes/no question is its own confirmation: no readback."""
    s = ctx.session
    if state.name != "intake.ask" or s.asking is None or s.asking_also:
        return False
    return expects_for(s.asking) == Expects.yes_no and list(facts) == [s.asking]


def hold(ctx: TurnContext, facts: dict[str, Any], approx: list[str] | None = None) -> None:
    """Mid-readback: a value for a key being read back replaces it; anything else waits its turn.

    New facts are never committed by the current readback's yes: they get a readback of their own.
    """
    s = ctx.session
    s.pending |= {k: v for k, v in facts.items() if k in s.pending}
    new = {k: v for k, v in facts.items() if k not in s.pending}
    s.queued = new | {k: v for k, v in s.queued.items() if k not in new}
    s.approx = [k for k in s.approx if k not in facts] + (approx or [])
    s.which_wrong = False


def intake_card(ctx: TurnContext, question_hi: str, asked: list[str]) -> str:
    about = "subject"
    keys = question_keys(candidates(ctx.session.scheme_focus))
    others = [k for k in keys if k not in asked and k not in ctx.session.confirmed]
    ages = thresholds(ctx, "age")
    return f"""You asked: "{question_hi}".
This question fills these catalog fields, about {about}:
{chr(10).join(field_spec(k) for k in asked) or "- (none)"}
The user may also say these, fill them too: {", ".join(others) or "none"}.
Put EVERY value the user gave in this message into ONE record_facts(about="{about}",
facts={{...}}), including ones said in passing ("pati guzar gaye" -> marital_status "widow",
"gaon mein rehti hoon" -> area_type "rural" and gender "female"). Never leave one out.
Money is rupees per YEAR: monthly x12, daily wage x26 x12. "Koi kamai nahi" -> annual_income 0.
"Pata nahi" -> unknown=[<key>]. A birth year ("1962 mein paida hui") -> facts.date_of_birth="1962".
An age range: if the whole range is on one side of every age limit ({ages}), record its lower
bound; otherwise put "age" in unknown.
Facts about anyone other than {about} go to that person (about="member:<name>") or are ignored.
If the answer is unclear, use say(purpose="clarify")."""


class Ask(FlowState):
    name = "intake.ask"
    allowed_tools = (RecordFacts, SwitchIntent, AnswerAboutScheme, Say)

    def expecting(self, ctx: TurnContext) -> Expects:
        key = ctx.session.asking
        if ctx.session.asking_also:
            return Expects.open
        return expects_for(key) if key else Expects.open

    def state_card(self, ctx: TurnContext) -> str:
        return intake_card(ctx, ctx.session.last.hi, asked_keys(ctx))

    def example(self, ctx: TurnContext) -> Line | None:
        keys = asked_keys(ctx)
        key = "_".join(keys) if keys else None
        if key and has(f"ask.{key}.example"):
            return line(ctx, f"ask.{key}.example")
        return line(ctx, "ask.generic.example")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        key = ctx.session.asking
        spec = catalog_field(key) if key else None
        expects = expects_for(key) if key else Expects.open
        if spec is not None and spec.choices and expects == Expects.choice:
            options = [
                pair("fallback.option", n=str(i), label=(c.label_hi, c.label_en))
                for i, c in enumerate(spec.choices, start=1)
            ]
            listed = (", ".join(h for h, _ in options), ", ".join(e for _, e in options))
            return pair("fallback.choice", options=listed), Expects.choice
        match expects:
            case Expects.yes_no:
                return line(ctx, "fallback.yes_no"), Expects.yes_no
            case Expects.number:
                return line(ctx, "fallback.number"), Expects.number
        return line(ctx, "fallback.open"), Expects.open

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if s.queued:
            keys = list(s.queued)[:MAX_READBACK]
            s.pending = {k: s.queued.pop(k) for k in keys}
            return Transition.go("intake.readback", reason="queued facts")
        again = ctx.scratch.pop("ask", None)
        keys = (
            [again]
            if again
            else next_questions(s.scheme_focus, s.confirmed, skip=[*s.unknown, *s.pending])
        )
        if not keys:
            s.asking, s.asking_also = None, []
            return Transition.go("elig.result", reason="nothing left to ask")
        key, also = keys[0], keys[1:]
        s.asking, s.asking_also, s.misses = key, also, 0
        expects = Expects.open if also else expects_for(key)
        self.say(ctx, "question", ask_line(ctx, key, also), expects=expects, field=key)
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, RecordFacts):
            return await take(self, call, ctx, merge=False)
        return await self.enter(ctx)


class Readback(FlowState):
    name = "intake.readback"
    allowed_tools = (Confirm, RecordFacts, Say)
    expects = Expects.yes_no
    model_may_clarify = False

    def expecting(self, ctx: TurnContext) -> Expects:
        return Expects.open if ctx.session.which_wrong else Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        said = ctx.session.last.hi
        if ctx.session.which_wrong:
            return f"""You read back: "{said}" and the user said something is wrong.
You asked which part. Return record_facts(about="subject", facts={{<key>: <corrected value>}})
with the corrected fact, or confirm(answer="no") if everything was wrong.
Keys: {", ".join(ctx.session.pending)}."""
        return f"""You read back: "{said}". The user is confirming or correcting.
Use confirm(yes) only when the user clearly says yes. New information goes through
record_facts, even when it comes with a yes.
haan / sahi / theek -> confirm(answer="yes"). nahi / galat -> confirm(answer="no").
corrections are only for the keys being read back, with a value the user said in THIS message:
"nahi, 62 saal" -> confirm(answer="no", corrections={{"age": 62}});
"haan, bas umar 62 hai" -> confirm(answer="yes", corrections={{"age": 62}}).
Anything else they tell you ("mahine ke teen hazaar", "pension nahi milti") is new
information -> record_facts(about="subject", facts={{...}}) with these fields only:
{compact_specs(question_keys(candidates(ctx.session.scheme_focus)))}.
Money is rupees per YEAR: monthly x12 ("mahine ke teen hazaar" -> annual_income 36000).
Keys being read back: {", ".join(ctx.session.pending)}."""

    def clarify_line(self, ctx: TurnContext) -> Line:
        if ctx.session.which_wrong:
            return line(ctx, "readback.which")
        return line(ctx, "readback.yes_no")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "readback.fallback"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if not s.pending:
            return Transition.go("intake.ask", reason="nothing to read back")
        if len(s.pending) > MAX_READBACK:
            keys = list(s.pending)
            s.queued = {k: s.pending.pop(k) for k in keys[MAX_READBACK:]} | s.queued
        parts = [describe(ctx, k, v) for k, v in s.pending.items()]
        facts = join_pairs(parts)
        self.say(ctx, "readback", line(ctx, "readback.wrap", facts=facts), facts=dict(s.pending))
        profile_changed(ctx)
        return Transition.stay()

    def commit(self, ctx: TurnContext, keys: list[str]) -> None:
        s = ctx.session
        for key in keys:
            s.confirmed[key] = s.pending.pop(key)
            s.committed.append(key)
        s.unknown = [u for u in s.unknown if u not in keys]
        profile_changed(ctx)

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, RecordFacts):
            return await take(self, call, ctx, merge=True)
        if isinstance(call, Confirm):
            return await self.on_confirm(call, ctx)
        return await self.enter(ctx)

    def is_readback(self, ctx: TurnContext) -> bool:
        return True

    def corrections(self, call: Confirm, ctx: TurnContext) -> dict[str, Any]:
        s = ctx.session
        # A "correction" that repeats what is pending or already confirmed changes nothing.
        return {
            k: v
            for k, v in check_facts(call.corrections).facts.items()
            if k not in NAME_KEYS and s.pending.get(k, s.confirmed.get(k)) != v
        }

    async def refused(self, call: Confirm, ctx: TurnContext) -> Transition:
        hold(ctx, self.corrections(call, ctx))
        ctx.session.misses += 1
        ctx.scratch["prefix"] = line(ctx, "yes_no.reask")
        return await self.enter(ctx)

    async def on_confirm(self, call: Confirm, ctx: TurnContext) -> Transition:
        s = ctx.session
        corrected = self.corrections(call, ctx)
        fixes = {k: v for k, v in corrected.items() if k in s.pending}
        new = {k: v for k, v in corrected.items() if k not in s.pending}
        s.queued = new | {k: v for k, v in s.queued.items() if k not in new}
        if s.which_wrong:
            s.which_wrong = False
            if call.answer == "no" and not fixes:
                s.pending = {}
                profile_changed(ctx)
                ctx.scratch["prefix"] = line(ctx, "sorry.again")
                return Transition.go("intake.ask", reason="all wrong")
            s.pending |= fixes
            return await self.enter(ctx)
        if call.answer == "yes":
            self.commit(ctx, [k for k in s.pending if k not in fixes])
            if fixes:
                s.pending = fixes
                return await self.enter(ctx)
            return Transition.go("intake.ask", reason="confirmed")
        if fixes:
            s.pending |= fixes
            return await self.enter(ctx)
        if len(s.pending) > 1:
            s.which_wrong = True
            self.say(ctx, "clarify", line(ctx, "readback.which"), expects=Expects.open)
            return Transition.stay("which fact is wrong")
        first = next(iter(s.pending))
        s.pending = {}
        profile_changed(ctx)
        ctx.scratch["prefix"] = line(ctx, "sorry.again")
        ctx.scratch["ask"] = first
        return Transition.go("intake.ask", reason="wrong")


STATES = (Ask(), Readback())
