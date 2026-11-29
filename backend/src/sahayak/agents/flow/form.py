"""FORM.ASK, FORM.READBACK, FORM.REVIEW and FORM.DECLARE: the form comes from the catalog JSON.

Code picks the next field and reads every number that must not reach a model (mobile, bank
account, IFSC) itself; the model only understands the other answers.
"""

import contextlib
from datetime import date
from typing import Any

from sahayak.agents.context import TurnContext
from sahayak.agents.facts import NAME_KEYS, catalog_field, check_facts, key_problems
from sahayak.agents.flow.base import FlowState
from sahayak.agents.flow.intake import compact_specs, describe, field_spec
from sahayak.agents.guards import has_devanagari
from sahayak.agents.normalise import IFSC_MASK, NUMBER_MASK, ascii_digits
from sahayak.agents.numbers import digits_from, ifsc_from, looks_like_aadhaar
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import has_form, short_name
from sahayak.agents.speech import add_prefix, cat, line, profile_changed, speak
from sahayak.agents.states import AgentState, Transition
from sahayak.agents.templates import Line, has, join_pairs, pair, rupees
from sahayak.agents.tools import (
    AnswerAboutScheme,
    Confirm,
    RecordFacts,
    Say,
    SwitchIntent,
    Tool,
)
from sahayak.eligibility.engine import ENGINE_KEYS, Profile
from sahayak.forms.catalog.schema import FieldType, Storage, load_catalog
from sahayak.forms.definitions import FORMS, FormField, FormSpec
from sahayak.forms.flow import ApplicationState, FlowError
from sahayak.forms.validation import FieldError, clean, mask_text

MAX_READBACK = 3
CODE_READ = frozenset({FieldType.phone, FieldType.account, FieldType.ifsc})
INPUT_TYPES = {
    FieldType.number: "number",
    FieldType.phone: "number",
    FieldType.account: "number",
    FieldType.date: "date",
    FieldType.choice: "choice",
    FieldType.boolean: "yes_no",
}
MAX_LENGTH = {FieldType.phone: 10, FieldType.account: 18, FieldType.ifsc: 11}
TEXT_MAX = 120


# the form, from the catalog


def spec_of(app: ApplicationState) -> FormSpec:
    return FORMS[app.scheme_id]


def form_field(app: ApplicationState, key: str) -> FormField | None:
    return spec_of(app).field(key)


def type_of(key: str) -> FieldType | None:
    spec = catalog_field(key)
    return spec.type if spec else None


def code_reads(key: str | None) -> bool:
    return key is not None and type_of(key) in CODE_READ


def is_account(key: str) -> bool:
    return type_of(key) == FieldType.account


def kept_in_session(key: str) -> bool:
    spec = catalog_field(key)
    return spec is not None and spec.storage == Storage.stored


def uses_rules(key: str) -> bool:
    return ENGINE_KEYS.get(key, key) in Profile.model_fields


def script_problems(values: dict[str, Any]) -> list[str]:
    """A field kept in Hindi (`..._hi`) is written in Devanagari, never in Latin letters."""
    return [
        f"facts.{k}: write it in Devanagari (Hindi script), for example Ramlal -> रामलाल."
        for k, v in values.items()
        if k.endswith("_hi") and isinstance(v, str) and v and not has_devanagari(v)
    ]


def label(key: str) -> Line:
    spec = catalog_field(key)
    return (spec.label_hi, spec.label_en) if spec else (key, key)


def expects_of(key: str | None) -> Expects:
    kind = type_of(key) if key else None
    match INPUT_TYPES.get(kind) if kind else None:
        case "yes_no":
            return Expects.yes_no
        case "number":
            return Expects.number
        case "choice":
            return Expects.choice
    return Expects.open


def input_meta(key: str) -> dict[str, Any]:
    """What the app needs to show this question as a field to type or tap."""
    spec = catalog_field(key)
    kind = spec.type if spec else FieldType.text
    max_length = MAX_LENGTH.get(kind, TEXT_MAX if INPUT_TYPES.get(kind) is None else None)
    return {
        "field": key,
        "label_hi": spec.label_hi if spec else key,
        "label_en": spec.label_en if spec else key,
        "type": INPUT_TYPES.get(kind, "text"),
        "max_length": max_length,
        "masked": kind == FieldType.account,
    }


def choice_options(key: str) -> list[dict[str, Any]]:
    spec = catalog_field(key)
    if spec is None:
        return []
    return [
        {"n": n, "hi": c.label_hi, "en": c.label_en, "value": c.value}
        for n, c in enumerate(spec.choices, start=1)
    ]


def next_field(app: ApplicationState) -> str | None:
    return next((f.id for f in spec_of(app).required if f.id not in app.values), None)


def groups(app: ApplicationState) -> list[tuple[Line, list[str]]]:
    """The review, one JSON section at a time: only what is filled, one name per person."""
    form = next(f for f in load_catalog().forms.values() if f.scheme_id == app.scheme_id)
    out: list[tuple[Line, list[str]]] = []
    for section in form.sections:
        keys = []
        for entry in section.fields:
            key = entry.key
            field = form_field(app, key)
            if field is None or field.at_portal or key not in app.values:
                continue
            if key.endswith("_en") and f"{key[:-3]}_hi" in app.values:
                continue
            keys.append(key)
        if keys:
            out.append(((section.title_hi, section.title_en), keys))
    return out


def grouped(digits: str, size: int) -> str:
    return " ".join(digits[i : i + size] for i in range(0, len(digits), size))


def mobile_groups(digits: str) -> str:
    return f"{digits[:5]} {digits[5:]}" if len(digits) == 10 else grouped(digits, 4)


def show(ctx: TurnContext, key: str, value: Any, *, review: bool = False) -> Line:
    """One value said aloud. A bank account is only ever its last 4 digits."""
    kind = type_of(key)
    if kind == FieldType.account:
        return line(ctx, "fact.bank_account_number", last4=str(value)[-4:])
    if kind == FieldType.phone:
        if review:
            return line(ctx, "fact.mobile.last4", last4=str(value)[-4:])
        return line(ctx, "fact.mobile", mobile=mobile_groups(str(value)))
    spec = catalog_field(key)
    if spec is not None and spec.same_as:
        return describe(ctx, spec.same_as, value)
    if kind in (FieldType.text, FieldType.date) and not has(f"fact.{key}"):
        hi, en = label(key)
        return pair("fact.generic", label=(hi.split(" (")[0], en.split(" (")[0]), value=str(value))
    return describe(ctx, key, value)


async def emit_all(ctx: TurnContext, events: list[Any]) -> None:
    for event in events:
        ctx.emit(event.type, **event.payload)


async def rules_change(state: FlowState, ctx: TurnContext, key: str, value: Any) -> Transition:
    """A fact the rules use changed on the form: the application closes and the rules run again."""
    s = ctx.session
    with contextlib.suppress(FlowError):
        await emit_all(ctx, await ctx.applications.cancel())
    s.clear_form()
    s.tasks = []
    add_prefix(ctx, line(ctx, "review.rules_change"))
    checked = check_facts({key: value}) if value != "" else None
    await FlowState.change(state, ctx, key)
    ctx.scratch.pop("ask", None)
    if checked is not None and key in checked.facts:
        s.pending = {key: checked.facts[key]}
        return Transition.go("intake.readback", reason=f"{key} changed on the form")
    ctx.scratch["ask"] = key
    return Transition.go("intake.ask", reason=f"{key} changed on the form")


async def write(ctx: TurnContext, values: dict[str, Any], source: str) -> None:
    s = ctx.session
    if values:
        await emit_all(ctx, await ctx.applications.set_values(values, source))
    kept = {k: v for k, v in values.items() if kept_in_session(k)}
    if kept:
        s.confirmed |= kept
        profile_changed(ctx)


class FormStart(AgentState):
    """System state: opens the application (or picks up the open one), then asks."""

    name = "form.start"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        task = s.active_task
        scheme = task.scheme_id if task else s.chosen_scheme
        if scheme is None:
            speak(ctx, self.name, "result", line(ctx, "end"), Expects.open.value)
            return Transition.wait_for_user("done", reason="nothing to start")
        if not has_form(scheme):
            speak(ctx, self.name, "result", line(ctx, "result.form_later"), Expects.open.value)
            return Transition.wait_for_user("done", reason="no form yet")
        open_now = await ctx.applications.current()
        if open_now is not None and open_now.scheme_id == scheme:
            return Transition.go("form.ask", reason="application already open")
        person = s.subject
        names = {
            k: v
            for k, v in (
                ("full_name_hi", person.name_hi if person else None),
                ("full_name_en", person.name_en if person else None),
            )
            if v
        }
        try:
            events = await ctx.applications.start(scheme, s.confirmed, names)
        except FlowError as exc:
            said = pair("form.not_opened", reason=(exc.hi, exc.en))
            speak(ctx, self.name, "result", said, Expects.open.value)
            return Transition.wait_for_user("done", reason="application not opened")
        await emit_all(ctx, events)
        s.clear_form()
        add_prefix(ctx, line(ctx, "form.opened", name=short_name(scheme)))
        return Transition.go("form.ask", reason="application opened")


class FormAsk(FlowState):
    name = "form.ask"
    allowed_tools = (RecordFacts, SwitchIntent, AnswerAboutScheme, Say)

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        if ctx.session.account_check:
            return (Confirm, SwitchIntent, Say)
        return self.allowed_tools

    def expecting(self, ctx: TurnContext) -> Expects:
        if ctx.session.account_check:
            return Expects.yes_no
        return expects_of(ctx.session.form_field)

    def goal(self, ctx: TurnContext) -> str:
        key = ctx.session.form_field or ""
        return f"the {label(key)[1]} for the form"

    def state_card(self, ctx: TurnContext) -> str:
        s = ctx.session
        if s.account_check:
            return """You asked whether the number just typed is the bank account number, not an
Aadhaar number. haan / khata hi hai -> confirm(answer="yes"). nahi / aadhaar tha ->
confirm(answer="no")."""
        key = s.form_field or ""
        others = [k for k in s.form_open if k != key and not code_reads(k)]
        keypad = [k for k in s.form_open if code_reads(k)]
        in_hindi = [k for k in [key, *others] if k.endswith("_hi")]
        hindi = (
            f'\nWrite {", ".join(in_hindi)} in Devanagari: "Ramlal" -> "रामलाल".'
            if in_hindi
            else ""
        )
        return f"""You asked for this field of the form: "{s.last.hi}".
{field_spec(key)}
Return record_facts(about="subject", facts={{"{key}": <value>}}).
The user may also give these fields of the same form; record them too:
{compact_specs(others) or "none"}.
Never record {", ".join(keypad) or "numbers"}: they are typed or read by code, not by you.
Use only the keys named here; never make up a key.{hindi}
Dates are YYYY-MM-DD.
"Pata nahi", no phone, or they will not give it -> record_facts(about="subject", facts={{}},
unknown=["{key}"]). If the answer is unclear, use say(purpose="clarify")."""

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if isinstance(call, RecordFacts):
            problems = key_problems(list(call.facts))
            problems += [
                f"facts.{k}: this number is typed on the keypad. Do not record it."
                for k in call.facts
                if code_reads(k)
            ]
            return problems + script_problems(call.facts)
        return super().validate(call, ctx)

    def example(self, ctx: TurnContext) -> Line | None:
        key = ctx.session.form_field
        if key and has(f"form.ask.{key}.example"):
            return line(ctx, f"form.ask.{key}.example")
        return None

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        expects = self.expecting(ctx)
        match expects:
            case Expects.yes_no:
                return line(ctx, "fallback.yes_no"), expects
            case Expects.number:
                return line(ctx, "fallback.number"), expects
        return line(ctx, "form.fallback.type"), expects

    def ask_line(self, ctx: TurnContext, key: str) -> Line:
        for candidate in (f"form.ask.{key}", f"ask.{key}"):
            if has(candidate):
                return line(ctx, candidate)
        return pair("ask.generic", label=label(key))

    def question_extra(self, key: str) -> dict[str, Any]:
        extra: dict[str, Any] = {"input": input_meta(key)}
        if type_of(key) == FieldType.choice:
            extra["options"] = choice_options(key)
        return extra

    def ask(
        self, ctx: TurnContext, key: str, kind: str = "question", said: Line | None = None
    ) -> Transition:
        s = ctx.session
        if s.form_field != key:
            s.form_tries = 0
        s.form_field = key
        self.say(
            ctx,
            kind,
            said or self.ask_line(ctx, key),
            expects=expects_of(key),
            field=key,
            **self.question_extra(key),
        )
        return Transition.stay()

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if s.form_queued:
            keys = list(s.form_queued)[:MAX_READBACK]
            s.form_pending = {k: s.form_queued.pop(k) for k in keys}
            return Transition.go("form.readback", reason="queued answers")
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        again = ctx.scratch.pop("ask", None)
        key = again or (s.form_field if s.form_back else None) or next_field(app)
        s.form_open = [f.id for f in spec_of(app).required if f.id not in app.values]
        if key is None:
            s.form_field, s.form_back = None, False
            return Transition.go("form.review", reason="every field filled")
        s.misses = 0
        return self.ask(ctx, key)

    def say(
        self,
        ctx: TurnContext,
        kind: str,
        said: Line,
        *,
        expects: Expects | None = None,
        field: str | None = None,
        **extra: object,
    ) -> None:
        key = ctx.session.form_field
        asking = kind != "paused" and not ctx.session.account_check
        if key and asking and "input" not in extra:
            extra = {**self.question_extra(key), **extra}
            field = field or key
        super().say(ctx, kind, said, expects=expects, field=field, **extra)

    # numbers code reads itself

    def read_by_code(self, ctx: TurnContext) -> str | None:
        key = ctx.session.form_field
        if not code_reads(key):
            return None
        assert key is not None
        raw = ascii_digits(ctx.user_text or "")
        if type_of(key) == FieldType.ifsc:
            code = ifsc_from(raw)
            if code is None and not any(ch.isdigit() for ch in raw):
                return None
            ctx.scratch["typed"] = {"key": key, "value": code}
            ctx.user_text = IFSC_MASK
            return "ifsc"
        digits, numeric = digits_from(raw)
        if not numeric:
            return None
        ctx.scratch["typed"] = {"key": key, "value": digits}
        ctx.user_text = NUMBER_MASK
        return "account" if is_account(key) else "mobile"

    async def typed(self, ctx: TurnContext, value: Any) -> Transition:
        s = ctx.session
        key, raw = value.get("key"), value.get("value")
        app = await ctx.applications.current()
        field = form_field(app, key) if app is not None else None
        if field is None or key != s.form_field:
            return await self.enter(ctx)
        try:
            if raw is None:
                raise FieldError(key, "", "")
            got = str(clean(field, raw, date.today()))
        except FieldError:
            return await self.bad_number(ctx, key, raw)
        if is_account(key):
            if looks_like_aadhaar(got) and not s.account_ok:
                s.account_check = True
                self.say(
                    ctx,
                    "clarify",
                    line(ctx, "form.account.not_aadhaar"),
                    expects=Expects.yes_no,
                    field=key,
                )
                return Transition.stay("looks like an Aadhaar number")
            s.account_check, s.account_ok = False, False
            await write(ctx, {key: got}, "answer")
            s.form_pending = {key: mask_text(got)}
        else:
            s.form_pending = {key: got}
        return Transition.go("form.readback", reason="read by code")

    async def bad_number(self, ctx: TurnContext, key: str, raw: Any) -> Transition:
        ctx.session.misses += 1
        kind = type_of(key)
        if kind == FieldType.ifsc:
            said = line(ctx, "form.ifsc.bad")
        else:
            which = "account" if kind == FieldType.account else "mobile"
            said = line(ctx, f"form.digits.{which}", n=str(len(str(raw or ""))))
        self.say(ctx, "clarify", said, field=key)
        return Transition.stay("not a valid number")

    # answers through the model

    def action_call(self, action: dict[str, Any], ctx: TurnContext) -> Tool | None:
        key = ctx.session.form_field
        ordinal = action.get("ordinal")
        if action.get("type") != "choose" or not isinstance(ordinal, int) or key is None:
            return None
        options = choice_options(key)
        if not 1 <= ordinal <= len(options):
            return None
        ctx.scratch["tapped"] = True
        return RecordFacts(
            tool="record_facts", about="subject", facts={key: options[ordinal - 1]["value"]}
        )

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        if isinstance(call, Confirm) and s.account_check:
            s.account_check = False
            if call.answer == "yes":
                s.account_ok = True
                return self.ask(ctx, s.form_field or "", said=line(ctx, "form.account.again"))
            return self.ask(
                ctx,
                s.form_field or "",
                said=cat(
                    line(ctx, "form.account.no_aadhaar"), self.ask_line(ctx, s.form_field or "")
                ),
            )
        if not isinstance(call, RecordFacts):
            return await self.enter(ctx)
        return await self.take(call, ctx)

    async def take(self, call: RecordFacts, ctx: TurnContext) -> Transition:
        s = ctx.session
        key = s.form_field
        app = await ctx.applications.current()
        if app is None or key is None:
            return await self.enter(ctx)
        if call.about.startswith("member:"):
            said = cat(line(ctx, "intake.other_person"), self.ask_line(ctx, key))
            self.say(ctx, "clarify", said)
            return Transition.stay("someone else's fact")
        checked = check_facts(call.facts)
        facts = {
            k: v
            for k, v in checked.facts.items()
            if form_field(app, k) is not None
            and not code_reads(k)
            and (k not in app.values or k == key)
        }
        if not facts:
            if key in call.unknown:
                return await self.cannot_answer(ctx, key)
            return await self.miss(ctx, None)
        if ctx.scratch.pop("tapped", False) or (
            list(facts) == [key] and expects_of(key) == Expects.yes_no
        ):
            await write(ctx, facts, "tap" if expects_of(key) == Expects.choice else "answer")
            return await self.after_answer(ctx)
        keys = list(facts)
        s.form_pending = {k: facts[k] for k in keys[:MAX_READBACK]}
        s.form_queued = {k: facts[k] for k in keys[MAX_READBACK:]} | s.form_queued
        return Transition.go("form.readback", reason="answers heard")

    async def after_answer(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if s.form_back:
            s.form_back, s.form_field = False, None
            return Transition.go("form.review", reason="edited from the review")
        s.form_field = None
        return await self.enter(ctx)

    async def cannot_answer(self, ctx: TurnContext, key: str) -> Transition:
        """A required field the user cannot give: offer help once, then hold the form."""
        s = ctx.session
        s.form_tries += 1
        if s.form_tries == 1:
            need = f"form.need.{key}" if has(f"form.need.{key}") else "form.need"
            self.say(
                ctx, "clarify", cat(line(ctx, need, label=label(key)), self.ask_line(ctx, key))
            )
            return Transition.stay("required field not known")
        s.form_tries = 0
        s.return_to = self.name
        self.say(ctx, "paused", line(ctx, "form.cannot", label=label(key)), expects=Expects.open)
        return Transition.wait_for_user("paused", reason="required field missing")


class FormReadback(FlowState):
    name = "form.readback"
    allowed_tools = (Confirm, RecordFacts, Say)
    expects = Expects.yes_no
    model_may_clarify = False

    def is_readback(self, ctx: TurnContext) -> bool:
        return True

    def state_card(self, ctx: TurnContext) -> str:
        keys = [k for k in ctx.session.form_pending if not code_reads(k)]
        return f"""You read back: "{ctx.session.last.hi}". The user is confirming or correcting.
haan / sahi / theek -> confirm(answer="yes"). nahi / galat -> confirm(answer="no").
A corrected value said in THIS message -> confirm(answer="no", corrections={{<key>: <value>}}),
only for these keys: {", ".join(keys) or "none"}. Never put a number typed on the keypad in
corrections."""

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if isinstance(call, Confirm):
            bad = [k for k in call.corrections if code_reads(k)]
            if bad:
                return [
                    f"corrections.{k}: typed on the keypad, never corrected by you." for k in bad
                ]
        return super().validate(call, ctx)

    def clarify_line(self, ctx: TurnContext) -> Line:
        return line(ctx, "readback.yes_no")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "readback.fallback"), Expects.yes_no

    def question_line(self, ctx: TurnContext) -> Line:
        facts = join_pairs([show(ctx, k, v) for k, v in ctx.session.form_pending.items()])
        return line(ctx, "readback.wrap", facts=facts)

    async def enter(self, ctx: TurnContext) -> Transition:
        if not ctx.session.form_pending:
            return Transition.go("form.ask", reason="nothing to read back")
        self.say(
            ctx, "readback", self.question_line(ctx), field=next(iter(ctx.session.form_pending))
        )
        return Transition.stay()

    def fixes(self, call: Confirm | RecordFacts, ctx: TurnContext) -> dict[str, Any]:
        raw = call.corrections if isinstance(call, Confirm) else call.facts
        pending = ctx.session.form_pending
        return {
            k: v
            for k, v in check_facts(
                {k: v for k, v in raw.items() if not code_reads(k)}
            ).facts.items()
            if k in pending and pending[k] != v
        }

    async def refused(self, call: Confirm, ctx: TurnContext) -> Transition:
        ctx.session.misses += 1
        ctx.scratch["prefix"] = line(ctx, "yes_no.reask")
        return await self.enter(ctx)

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        if isinstance(call, RecordFacts):
            s.form_pending |= self.fixes(call, ctx)
            return await self.enter(ctx)
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        fixes = self.fixes(call, ctx)
        if fixes:
            s.form_pending |= fixes
            return await self.enter(ctx)
        if call.answer == "yes":
            return await self.commit(ctx)
        first = next(iter(s.form_pending))
        s.form_pending = {}
        ctx.scratch["prefix"] = line(ctx, "sorry.again")
        ctx.scratch["ask"] = first
        return Transition.go("form.ask", reason="wrong")

    async def commit(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        values = {k: v for k, v in s.form_pending.items() if not is_account(k)}
        try:
            await write(ctx, values, "answer")
        except FlowError as exc:
            s.form_pending = {}
            if exc.field:
                ctx.scratch["ask"] = exc.field
                ctx.scratch["prefix"] = line(ctx, "form.invalid", label=label(exc.field))
            return Transition.go("form.ask", reason="not accepted by the form")
        s.form_pending = {}
        if s.form_queued:
            return Transition.go("form.ask", reason="more answers queued")
        if s.form_back:
            s.form_back, s.form_field = False, None
            return Transition.go("form.review", reason="edited from the review")
        s.form_field = None
        return Transition.go("form.ask", reason="confirmed")


class FormReview(FlowState):
    name = "form.review"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    own_intents = frozenset({"repeat"})

    def expecting(self, ctx: TurnContext) -> Expects:
        return Expects.choice if ctx.session.review_which else Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        s = ctx.session
        filled = ", ".join(k for k in s.form_filled if not code_reads(k))
        if s.review_which:
            return f"""You asked which part is wrong. The options: {", ".join(s.review_which)}.
The user names one -> confirm(answer="no", corrections={{<key>: ""}}), or with the right value
-> confirm(answer="no", corrections={{<key>: <value>}})."""
        return f"""You read back part of the form: "{s.last.hi}".
haan / sahi -> confirm(answer="yes"). nahi / galat -> confirm(answer="no").
"X galat hai" with the right value -> confirm(answer="no", corrections={{<key>: <value>}});
without a value -> confirm(answer="no", corrections={{<key>: ""}}).
Keys on the form: {filled}. A number typed on the keypad (mobile, bank account, IFSC) is never
given a value by you: use "" for it.
"Poora form sunaiye", "phir se sunao" -> switch_intent(intent="repeat")."""

    def may_reask(self, keys: list[str], ctx: TurnContext) -> bool:
        return all(k in ctx.session.form_filled for k in keys)

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if isinstance(call, Confirm):
            typed = [k for k, v in call.corrections.items() if code_reads(k) and v != ""]
            if typed:
                return [f'corrections.{k}: typed on the keypad. Use "" for it.' for k in typed]
            if script_problems(call.corrections):
                return script_problems(call.corrections)
        return super().validate(call, ctx)

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        parts = groups(app)
        s.form_filled = list(app.values)
        s.review_which = []
        index = s.review_group or 0
        if index >= len(parts):
            s.review_group = None
            return Transition.go("form.declare", reason="review done")
        if s.review_group is None:
            add_prefix(ctx, line(ctx, "review.start"))
        s.review_group = index
        title, keys = parts[index]
        facts = join_pairs([show(ctx, k, app.values[k], review=True) for k in keys])
        said = line(ctx, "review.group", title=title, facts=facts)
        if index == len(parts) - 1 and any(f.at_portal for f in spec_of(app).fields):
            said = cat(line(ctx, "review.aadhaar_at_portal"), said)
        self.say(ctx, "readback", said, expects=Expects.yes_no)
        return Transition.stay()

    async def read_all(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        parts = groups(app)
        facts = join_pairs(
            [show(ctx, k, app.values[k], review=True) for _, keys in parts for k in keys]
        )
        s.review_group = max(len(parts) - 1, 0)
        s.review_which = []
        self.say(ctx, "readback", line(ctx, "review.all", facts=facts), expects=Expects.yes_no)
        return Transition.stay("read the whole form")

    def action_call(self, action: dict[str, Any], ctx: TurnContext) -> Tool | None:
        which = ctx.session.review_which
        ordinal = action.get("ordinal")
        if action.get("type") != "choose" or not isinstance(ordinal, int):
            return None
        if not 1 <= ordinal <= len(which):
            return None
        return Confirm(tool="confirm", answer="no", corrections={which[ordinal - 1]: ""})

    async def change(self, ctx: TurnContext, field: str) -> Transition:
        app = await ctx.applications.current()
        if app is None or field not in app.values:
            return await super().change(ctx, field)
        return await self.edit(ctx, {field: ""})

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        if isinstance(call, SwitchIntent) and call.intent == "repeat":
            return await self.read_all(ctx)
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        if call.answer == "yes" and not call.corrections:
            s.review_group = (s.review_group or 0) + 1
            return await self.enter(ctx)
        return await self.edit(ctx, dict(call.corrections))

    async def edit(self, ctx: TurnContext, corrections: dict[str, Any]) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        wanted = {k: v for k, v in corrections.items() if form_field(app, k) is not None}
        if not wanted:
            parts = groups(app)
            index = min(s.review_group or 0, max(len(parts) - 1, 0))
            keys = [k for k in (parts[index][1] if parts else []) if k not in NAME_KEYS]
            if len(keys) == 1:
                return self.reopen(ctx, keys[0])
            s.review_which = keys
            options = [
                {"n": n, "hi": label(k)[0], "en": label(k)[1], "field": k}
                for n, k in enumerate(keys, start=1)
            ]
            self.say(
                ctx, "clarify", line(ctx, "review.which"), expects=Expects.choice, options=options
            )
            return Transition.stay("which one is wrong")
        key, value = next(iter(wanted.items()))
        if key in NAME_KEYS:
            s.review_which = []
            said = cat(line(ctx, "review.name_from_aadhaar"), self.question_line(ctx))
            self.say(ctx, "clarify", said, expects=Expects.yes_no)
            return Transition.stay("names come from Aadhaar")
        if uses_rules(key) and key in s.confirmed:
            return await rules_change(self, ctx, key, value)
        if value == "" or code_reads(key):
            return self.reopen(ctx, key)
        checked = check_facts({key: value})
        if key not in checked.facts:
            return self.reopen(ctx, key)
        s.review_which = []
        s.form_back = True
        s.form_field = key
        s.form_pending = {key: checked.facts[key]}
        return Transition.go("form.readback", reason=f"{key} corrected on the review")

    def reopen(self, ctx: TurnContext, key: str) -> Transition:
        s = ctx.session
        s.review_which = []
        s.form_back = True
        s.form_field = key
        ctx.scratch["ask"] = key
        return Transition.go("form.ask", reason=f"change {key}")


class FormDeclare(FlowState):
    name = "form.declare"
    allowed_tools = (Confirm, Say)
    expects = Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        return f"""You read the declaration: "{ctx.session.last.hi}" and asked if it is true.
haan / sach hai -> confirm(answer="yes"). nahi -> confirm(answer="no").
A fact that makes it untrue ("pension milti hai") -> confirm(answer="no",
corrections={{"other_pension": true}}). Scared or worried by "apradh" -> say(purpose="reassure").
Does not understand -> say(purpose="clarify")."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    def items(self, ctx: TurnContext, app: ApplicationState) -> list[Line]:
        person = ctx.session.subject
        name: Line = (
            (person.name_hi or person.name_en or "", person.name_en or person.name_hi or "")
            if person
            else ("", "")
        )
        income = app.values.get("household_annual_income", app.values.get("annual_income"))
        values: dict[str, Any] = {
            "name": name,
            "income": rupees(int(income)) if isinstance(income, int) else "",
        }
        out = []
        n = 1
        while has(f"declare.{app.scheme_id}.{n}"):
            out.append(line(ctx, f"declare.{app.scheme_id}.{n}", **values))
            n += 1
        return out or [line(ctx, "declare.true")]

    def whole(self, ctx: TurnContext, app: ApplicationState) -> Line:
        return line(ctx, "declare.wrap", items=join_pairs(self.items(ctx, app)))

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is None:
            return Transition.go("form.start", reason="no open application")
        if app.declaration is not None:
            return Transition.go("submit.consent", reason="already declared")
        items = self.items(ctx, app)
        if s.declare_item is None:
            self.say(ctx, "question", self.whole(ctx, app))
        else:
            self.say(ctx, "question", line(ctx, "declare.one", item=items[s.declare_item]))
        return Transition.stay()

    async def on_say(self, call: Say, ctx: TurnContext) -> Transition:
        if call.purpose == "reassure":
            self.say(ctx, "clarify", cat(line(ctx, "declare.reassure"), self.question_line(ctx)))
            return Transition.stay("reassured")
        return await super().on_say(call, ctx)

    async def miss(self, ctx: TurnContext, said: Line | None) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is not None and s.declare_item is None and len(self.items(ctx, app)) > 1:
            s.declare_item = 0
            return await self.enter(ctx)
        return await super().miss(ctx, said)

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        app = await ctx.applications.current()
        if app is None or not isinstance(call, Confirm):
            return await self.enter(ctx)
        if call.answer == "no" or call.corrections:
            changed = {k: v for k, v in call.corrections.items() if uses_rules(k)}
            if changed:
                key, value = next(iter(changed.items()))
                return await rules_change(self, ctx, key, value)
        if call.answer == "no":
            s.declare_item, s.return_to = None, self.name
            self.say(ctx, "paused", line(ctx, "declare.cannot"), expects=Expects.open)
            return Transition.wait_for_user("paused", reason="not declared")
        items = self.items(ctx, app)
        if s.declare_item is not None and s.declare_item + 1 < len(items):
            s.declare_item += 1
            return await self.enter(ctx)
        s.declare_item = None
        hi, en = self.whole(ctx, app)
        await emit_all(ctx, await ctx.applications.declare(hi, en))
        return Transition.go("submit.consent", reason="declared")


STATES = (FormStart(), FormAsk(), FormReadback(), FormReview(), FormDeclare())
