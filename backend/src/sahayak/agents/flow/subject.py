"""Who this session is for. No fact is kept and no stored detail is spoken until this settles."""

from typing import Any

from sahayak.agents.affirm import said_yes
from sahayak.agents.context import TurnContext
from sahayak.agents.facts import NAME_KEYS, check_facts
from sahayak.agents.flow.base import FlowState
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import scheme_name
from sahayak.agents.session import Person
from sahayak.agents.speech import line, profile_changed, speak
from sahayak.agents.states import AgentState, Transition
from sahayak.agents.templates import Line, join, pair
from sahayak.agents.tools import Confirm, PickPerson, RecordFacts, Say, SwitchIntent, Tool
from sahayak.documents.names import appears_in, appears_in_devanagari, heard_devanagari_name

RELATIONS = ("mother", "father", "spouse", "son", "daughter", "other")
RELATION_WORDS = {
    "maa": "mother",
    "mummy": "mother",
    "mata": "mother",
    "amma": "mother",
    "माँ": "mother",
    "माता": "mother",
    "pita": "father",
    "papa": "father",
    "पिता": "father",
    "pati": "spouse",
    "patni": "spouse",
    "husband": "spouse",
    "wife": "spouse",
    "beta": "son",
    "बेटा": "son",
    "beti": "daughter",
    "बेटी": "daughter",
}
RELATION_LIST = ", ".join(RELATIONS)
SOMEONE_NEW = "someone_new"
SHOWN = 4


def relation_of(said: str | None) -> str | None:
    if not said:
        return None
    word = said.strip().casefold()
    if word in ("self", "khud", "main", "apne liye"):
        return "self"
    if word in RELATIONS:
        return word
    return RELATION_WORDS.get(word, "other")


def relation_line(person: Person) -> Line:
    return pair(f"relation.{person.relation}" if person.relation else "relation.other")


def name_line(person: Person) -> Line:
    return person.name_hi or person.name_en or "", person.name_en or person.name_hi or ""


def option_line(person: Person) -> Line:
    if person.is_self:
        return pair("subject.option.self")
    return pair("subject.option.person", name=name_line(person), relation=relation_line(person))


def option_items(people: list[Person], *, someone_else: bool = True) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    for n, person in enumerate(people, start=1):
        name = name_line(person)
        who = pair("subject.item.self") if person.is_self else relation_line(person)
        items.append({"n": n, "hi": f"{name[0]} ({who[0]})", "en": f"{name[1]} ({who[1]})"})
    if someone_else:
        hi, en = pair("subject.item.someone_new")
        items.append({"n": len(people) + 1, "hi": hi, "en": en, "new": True})
    return items


def options_line(people: list[Person], *, someone_else: bool = True) -> Line:
    parts = [option_line(p) for p in people]
    if someone_else:
        parts.append(pair("subject.option.someone_else"))
    word_hi, word_en = pair("subject.or")
    return join([hi for hi, _ in parts], word_hi), join([en for _, en in parts], word_en)


def same_name(a: dict[str, object], b: dict[str, object]) -> bool:
    def bare(value: object) -> str:
        return "".join(str(value).split()).casefold()

    return all(bare(a.get(k)) == bare(b.get(k)) for k in NAME_KEYS)


def names_match(said: str, person: Person) -> bool:
    said = said.casefold().strip()
    for name in (person.name_hi, person.name_en):
        if not name:
            continue
        name = name.casefold()
        if said == name or set(said.split()) <= set(name.split()):
            return True
    return False


class Unknown(AgentState):
    name = "subject.unknown"

    async def handle(self, ctx: TurnContext) -> Transition:
        return Transition.go("subject.check_people", reason="new conversation")


class CheckPeople(AgentState):
    name = "subject.check_people"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        people = await ctx.people.people()
        named = [p for p in people if p.name_hi and p.name_en]
        s.options = named
        if not named:
            s.candidate = people[0] if people else Person(is_self=True)
            return Transition.go("subject.confirm_self", reason="nobody known yet")
        work = await ctx.people.open_work()
        if work is not None and len(named) == 1:
            s.candidate = named[0]
            return Transition.go("subject.active", reason="the only person, with open work")
        if work is not None:
            s.candidate, s.open_work = work.person, [work.scheme_id]
            return Transition.go("subject.offer_open_work", reason="unfinished application")
        return Transition.go("subject.choose", reason="several people")


class ConfirmSelf(FlowState):
    name = "subject.confirm_self"
    allowed_tools = (Confirm, PickPerson, SwitchIntent, Say)
    expects = Expects.yes_no
    card = """You asked whether the user came for themselves.
haan / ji / apne liye -> confirm(yes). nahi -> confirm(no).
"Nahi, meri maa ke liye" -> pick_person(relation="mother").
Relations: mother, father, spouse, son, daughter, other."""

    async def enter(self, ctx: TurnContext) -> Transition:
        first = not ctx.session.last.hi
        if first:
            self.say(ctx, "greeting", pair("greet.self_check"))
        else:
            self.say(ctx, "question", pair("subject.self_check"))
        return Transition.stay()

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("fallback.yes_no"), Expects.yes_no

    def example(self, ctx: TurnContext) -> Line | None:
        return pair("subject.yes_no")

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        me = s.candidate or Person(is_self=True)
        if isinstance(call, Confirm) and call.answer == "yes":
            s.candidate = me
            if me.name_hi and me.name_en:
                return Transition.go("subject.active", reason="for themselves")
            return Transition.go("subject.new", reason="their own name first")
        relation = relation_of(call.relation) if isinstance(call, PickPerson) else None
        if relation == "self":
            s.candidate = me
            return Transition.go("subject.new", reason="their own name first")
        if isinstance(call, Confirm | PickPerson):
            s.candidate = Person(is_self=False, relation=relation or "")
            return Transition.go("subject.new", reason="for someone else")
        return await self.miss(ctx, None)


class New(FlowState):
    """Name (and relation, for someone else), read back in Devanagari and Latin letters."""

    name = "subject.new"
    allowed_tools = (RecordFacts, PickPerson, Confirm, SwitchIntent, Say)

    def person(self, ctx: TurnContext) -> Person:
        s = ctx.session
        if s.candidate is None:
            s.candidate = Person(is_self=True)
        return s.candidate

    def step(self, ctx: TurnContext) -> str:
        s, person = ctx.session, self.person(ctx)
        if s.pending:
            return "readback"
        if person.name_hi and not person.is_self and not person.relation:
            return "relation"
        return "name"

    def expecting(self, ctx: TurnContext) -> Expects:
        return Expects.yes_no if self.step(ctx) == "readback" else Expects.open

    def is_readback(self, ctx: TurnContext) -> bool:
        return self.step(ctx) == "readback"

    async def refused(self, call: Confirm, ctx: TurnContext) -> Transition:
        s = ctx.session
        corrected = {k: v for k, v in check_facts(call.corrections).facts.items() if k in NAME_KEYS}
        if len(corrected) == len(NAME_KEYS) and not same_name(corrected, s.pending):
            s.pending = corrected
        s.misses += 1
        ctx.scratch["prefix"] = line(ctx, "yes_no.reask")
        return await self.enter(ctx)

    def state_card(self, ctx: TurnContext) -> str:
        s, person = ctx.session, self.person(ctx)
        match self.step(ctx):
            case "readback":
                return f"""You read back the name "{s.pending.get("full_name_hi")}" \
({s.pending.get("full_name_en")}). The user is confirming or correcting it.
haan / sahi / theek -> confirm(yes). nahi / galat -> confirm(no).
A corrected name in the same breath ("nahi, Kamla") -> confirm(answer="no",
corrections={{"full_name_hi": "<Devanagari>", "full_name_en": "<Latin letters>"}})."""
            case "relation":
                return f"""You asked how {person.name_en} is related to the user.
Return pick_person(relation=<one of: {RELATION_LIST}>)."""
        whose = "the user's own" if person.is_self else "the person's"
        return f"""You asked for {whose} name.
Return record_facts(about="subject", facts={{"full_name_hi": "<the name in Devanagari>",
"full_name_en": "<the same name in Latin letters>"}}).
A name said or typed in English letters ("Yash", "my name is Ravi") is still the answer:
write it in Devanagari for full_name_hi. Never reply with say when a name was given.
Keep every part of the name ("Devi", "Kumari", "Singh", "Prasad"); drop honorifics
(ji, shri, smt). Letters spelt one at a time ("क म ला", "K A M L A") are joined into the name.
Never guess gender or marital status from a name. A relation said with no name
("meri maa") -> pick_person(relation=<one of: {RELATION_LIST}>)."""

    def goal(self, ctx: TurnContext) -> str:
        whose = "the user's own" if self.person(ctx).is_self else "the person's"
        match self.step(ctx):
            case "readback":
                return f"whether {whose} name, as read back, is right (yes or no)"
            case "relation":
                return f"how {self.person(ctx).name_en} is related to the user"
        return f"{whose} name. Any name counts, said in any language or spelling."

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        match self.step(ctx):
            case "readback":
                return line(ctx, "fallback.yes_no"), Expects.yes_no
            case "relation":
                return pair("subject.ask_relation.fallback"), Expects.choice
        return line(ctx, "subject.ask_name.fallback"), Expects.open

    def example(self, ctx: TurnContext) -> Line | None:
        return line(ctx, "subject.ask_name.example") if self.step(ctx) == "name" else None

    def clarify_line(self, ctx: TurnContext) -> Line:
        if self.step(ctx) == "readback":
            return line(ctx, "readback.yes_no")
        return super().clarify_line(ctx)

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        self.person(ctx)
        match self.step(ctx):
            case "readback":
                fact = line(
                    ctx,
                    "fact.full_name",
                    name=(s.pending["full_name_hi"], s.pending["full_name_en"]),
                )
                self.say(ctx, "readback", line(ctx, "readback.wrap", facts=fact), field="name")
                profile_changed(ctx)
            case "relation":
                self.say(ctx, "question", pair("subject.ask_relation"), field="relation")
            case _:
                s.asking = "name"
                self.say(ctx, "question", line(ctx, "subject.ask_name"), field="name")
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s, person = ctx.session, self.person(ctx)
        if isinstance(call, RecordFacts):
            checked = check_facts(call.facts)
            names = {k: checked.facts[k] for k in NAME_KEYS if k in checked.facts}
            s.queued.update({k: v for k, v in checked.facts.items() if k not in NAME_KEYS})
            if len(names) < len(NAME_KEYS):
                return await self.miss(ctx, None)
            heard = ctx.user_text
            if heard and not (
                appears_in(str(names["full_name_en"]), heard)
                or appears_in_devanagari(str(names["full_name_hi"]), heard)
            ):
                ctx.emit("guard.rejected", state=self.name, problems=["the name was not said"])
                return await self.miss(ctx, None)
            said_hi = heard_devanagari_name(heard) if heard else None
            if said_hi and not appears_in_devanagari(str(names["full_name_hi"]), heard or ""):
                names["full_name_hi"] = said_hi
            if s.pending and same_name(names, s.pending):
                # The name read back again is not a correction: a yes confirms it.
                confirm = Confirm(tool="confirm", answer="yes")
                if said_yes(ctx.user_text) or ctx.user_text is None:
                    return await self.on_confirm(confirm, ctx)
                ctx.emit("confirm.refused", state=self.name)
                return await self.refused(confirm, ctx)
            s.pending = names
            return await self.enter(ctx)
        if isinstance(call, PickPerson):
            relation = relation_of(call.relation)
            if relation and relation != "self" and not person.is_self:
                person.relation = relation
            if person.name_hi and (person.is_self or person.relation):
                return Transition.go("subject.active", reason="named")
            return await self.enter(ctx)
        if isinstance(call, Confirm):
            return await self.on_confirm(call, ctx)
        return await self.enter(ctx)

    async def on_confirm(self, call: Confirm, ctx: TurnContext) -> Transition:
        s, person = ctx.session, self.person(ctx)
        if not s.pending:
            return await self.miss(ctx, None)
        corrected = {k: v for k, v in check_facts(call.corrections).facts.items() if k in NAME_KEYS}
        if len(corrected) == len(NAME_KEYS) and not same_name(corrected, s.pending):
            s.pending = corrected
            return await self.enter(ctx)
        if call.answer == "no":
            s.pending = {}
            s.name_tries += 1
            profile_changed(ctx)
            ctx.scratch["prefix"] = line(ctx, "name.spell" if s.name_tries >= 2 else "name.again")
            return await self.enter(ctx)
        person.name_hi, person.name_en = s.pending["full_name_hi"], s.pending["full_name_en"]
        s.pending, s.name_tries = {}, 0
        if not person.is_self and not person.relation:
            return await self.enter(ctx)
        return Transition.go("subject.active", reason="name confirmed")


class Choose(FlowState):
    name = "subject.choose"
    allowed_tools = (PickPerson, SwitchIntent, Say)
    expects = Expects.choice

    def shown(self, ctx: TurnContext) -> list[Person]:
        return ctx.session.options[:SHOWN]

    def action_call(self, action: dict[str, Any], ctx: TurnContext) -> Tool | None:
        ordinal = action.get("ordinal")
        if action.get("type") != "choose" or not isinstance(ordinal, int) or ordinal < 1:
            return None
        return PickPerson(tool="pick_person", ordinal=ordinal)

    def state_card(self, ctx: TurnContext) -> str:
        shown = self.shown(ctx)
        listed = "\n".join(
            f"{i}. {'the user themself' if p.is_self else f'{p.name_en} ({p.relation})'}"
            for i, p in enumerate(shown, start=1)
        )
        return f"""The user is choosing who this session is for:
{listed}
{len(shown) + 1}. someone else
"pehla", "ek", "1" -> pick_person(ordinal=1). A name -> pick_person(name=...).
A relation word ("maa", "beta") -> pick_person(relation=<one of: {RELATION_LIST}>).
"Koi aur" / someone not listed -> pick_person(ordinal={len(shown) + 1})."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return self.question_line(ctx), Expects.choice

    async def enter(self, ctx: TurnContext) -> Transition:
        options = options_line(self.shown(ctx))
        items = option_items(self.shown(ctx))
        if not ctx.session.last.hi:
            self.say(ctx, "greeting", pair("greet.choose", options=options), options=items)
        else:
            self.say(ctx, "question", pair("subject.choose", options=options), options=items)
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, PickPerson):
            ctx.scratch["pick"] = call
            return Transition.go("subject.resolve", reason="picked")
        return await self.enter(ctx)


class Resolve(AgentState):
    name = "subject.resolve"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        pick: PickPerson = ctx.scratch.pop("pick")
        shown, everyone = s.options[:SHOWN], await ctx.people.people()
        relation = relation_of(pick.relation)
        if pick.ordinal is not None:
            if pick.ordinal == len(shown) + 1:
                matches: list[Person] = []
            else:
                matches = (
                    shown[pick.ordinal - 1 : pick.ordinal] if pick.ordinal <= len(shown) else []
                )
        elif pick.name_said:
            matches = [p for p in everyone if names_match(pick.name_said, p)]
        else:
            matches = [
                p for p in everyone if (p.is_self if relation == "self" else p.relation == relation)
            ]
        if len(matches) == 1:
            s.candidate = matches[0]
            return Transition.go("subject.confirm", reason="one match")
        if matches:
            s.options = matches
            return Transition.go("subject.disambiguate", reason="several matches")
        if pick.ordinal is not None and pick.ordinal > len(shown) + 1:
            return Transition.go("subject.choose", reason="no such option")
        s.candidate = Person(is_self=False, relation="" if relation in (None, "self") else relation)
        return Transition.go("subject.new", reason="someone new")


class Disambiguate(Choose):
    name = "subject.disambiguate"

    def state_card(self, ctx: TurnContext) -> str:
        return (
            super().state_card(ctx)
            + "\nThey share a name; tell them apart by relation or by position."
        )

    async def enter(self, ctx: TurnContext) -> Transition:
        shown = self.shown(ctx)
        said = pair(
            "subject.disambiguate",
            name=name_line(shown[0]),
            options=options_line(shown, someone_else=False),
        )
        self.say(ctx, "question", said, options=option_items(shown, someone_else=False))
        return Transition.stay()


class Confirm_(FlowState):
    name = "subject.confirm"
    allowed_tools = (Confirm, SwitchIntent, Say)
    expects = Expects.yes_no
    card = """You read back who this session is for (name and relation only).
haan / sahi -> confirm(yes). nahi / koi aur -> confirm(no)."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        person = ctx.session.candidate or Person()
        if person.is_self:
            said = pair("subject.self_check")
        else:
            said = pair("subject.confirm", name=name_line(person), relation=relation_line(person))
        self.say(ctx, "question", said)
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        if call.answer == "yes":
            person = ctx.session.candidate or Person()
            if person.name_hi and person.name_en:
                return Transition.go("subject.active", reason="confirmed")
            return Transition.go("subject.new", reason="name not known in both scripts")
        ctx.session.options = await ctx.people.people()
        return Transition.go("subject.choose", reason="not this person")


class OfferOpenWork(Confirm_):
    name = "subject.offer_open_work"
    card = """You asked whether to continue an unfinished application.
haan -> confirm(yes). nahi / kuch aur -> confirm(no)."""

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        person = s.candidate or Person()
        scheme = scheme_name(s.open_work[0]) if s.open_work else ("", "")
        self.say(ctx, "greeting", pair("subject.open_work", name=name_line(person), scheme=scheme))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if isinstance(call, Confirm) and call.answer == "yes":
            return Transition.go("subject.confirm", reason="continue open work")
        ctx.session.options = await ctx.people.people()
        return Transition.go("subject.choose", reason="something else")


class Active(AgentState):
    name = "subject.active"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        person = await ctx.people.save(s.candidate or Person())
        s.subject, s.candidate, s.options, s.open_work = person, None, [], []
        assert person.person_id is not None
        if s.renaming:
            s.renaming = False
            profile_changed(ctx)
            back = "intake.ask" if s.confirmed or s.scheme_focus else "welcome.greet"
            return Transition.go(back, reason="name changed")
        s.offer = "resume" if s.restore(person.person_id) else None
        ctx.emit("subject.selected", person_id=person.person_id, relation=person.relation)
        profile_changed(ctx)
        return Transition.go("welcome.greet", reason="subject settled")


class SwitchRequested(AgentState):
    name = "subject.switch_requested"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if s.subject is not None:
            said = pair("subject.switch_saved", name=name_line(s.subject))
            speak(ctx, self.name, "clarify", said, Expects.open.value)
            s.stash()
            s.subject = None
        s.return_to = None
        s.options = await ctx.people.people()
        return Transition.go("subject.choose", reason="switch person")


STATES: tuple[AgentState, ...] = (
    Unknown(),
    CheckPeople(),
    ConfirmSelf(),
    New(),
    Choose(),
    Resolve(),
    Disambiguate(),
    Confirm_(),
    OfferOpenWork(),
    Active(),
    SwitchRequested(),
)
