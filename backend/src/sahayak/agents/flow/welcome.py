"""WELCOME.GREET: introduce Sahayak in one breath and route the first thing the user says."""

from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.flow.intake import field_spec, take
from sahayak.agents.flow.subject import name_line
from sahayak.agents.intake import candidates, question_keys, scheme_ids
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import entry, scheme_name
from sahayak.agents.speech import cat, line
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, pair
from sahayak.agents.tools import (
    AnswerAboutScheme,
    Confirm,
    RecordFacts,
    Say,
    SwitchIntent,
    Tool,
)

UNSUPPORTED = "unsupported"
PENSIONS = ("up_old_age_pension", "up_widow_pension")
BASE_TOOLS = (RecordFacts, SwitchIntent, AnswerAboutScheme, Say)


def focus_values(raw: object) -> list[str]:
    if isinstance(raw, str):
        return [v.strip() for v in raw.split(",") if v.strip()]
    if isinstance(raw, list):
        return [str(v).strip() for v in raw]
    return []


def focus_problems(values: list[str]) -> list[str]:
    allowed = scheme_ids() | {UNSUPPORTED}
    bad = [v for v in values if v not in allowed]
    if not bad:
        return []
    return [f"scheme_focus: {', '.join(bad)} not known. Use: {', '.join(sorted(allowed))}."]


class Greet(FlowState):
    name = "welcome.greet"
    own_intents = frozenset()
    reserved_keys = frozenset({"scheme_focus"})
    model_may_clarify = False

    def goal(self, ctx: TurnContext) -> str:
        return (
            "what the user wants help with: a scheme to apply for, the status of a form, a "
            "complaint, or someone else to check for. Facts about their own life count too."
        )

    def tools(self, ctx: TurnContext) -> tuple[type[Tool], ...]:
        return (*BASE_TOOLS, Confirm) if ctx.session.offer else BASE_TOOLS

    def expecting(self, ctx: TurnContext) -> Expects:
        return Expects.yes_no if ctx.session.offer else Expects.open

    def state_card(self, ctx: TurnContext) -> str:
        keys = question_keys(candidates([]))
        ids = ", ".join(sorted(scheme_ids()))
        fields = "\n".join(field_spec(k) for k in keys)
        card = f"""The user just heard the greeting. Decide what they want:
- They say ANY fact about their own life (husband died, age, village or town, income, a
  pension they get or do not get) -> record_facts(about="subject", facts={{...}}) with every
  fact they said, even when they also mention a pension or a scheme. "Koi pension nahi
  milti" is a fact (other_pension false), not a request. Use ONLY these keys:
{fields}
  If they also name a scheme, add facts.scheme_focus="<id>" (a string; several:
  "<id>,<id>"), with ids from the list below.
- They only state a need, with no fact about their life ("pension chahiye", "form bharna
  hai") -> switch_intent(intent="apply", scheme_focus=[...]). Put any scheme they name in
  scheme_focus, from: {ids}.
  "Pension" alone -> {", ".join(PENSIONS)}. A scheme or service we do not do ("Ayushman card",
  "kisan wala paisa", "ration card mein naam judwana") -> ["{UNSUPPORTED}"].
- They ask about status ("kab aayegi") -> switch_intent(track).
- They want to complain -> switch_intent(complain).
- They want to find schemes for themselves or ask what they can get ("yojana dhoondhni hai",
  "mere liye kaun si yojana hai", "mujhe kya mil sakta hai") -> switch_intent(intent="apply",
  scheme_focus=[]). The facts will decide which schemes fit.
- They ask what you can do ("aap kya karte ho", "kya kya kar sakte ho") -> switch_intent(help).
  A need is never help, even when it is said as a question.
- They want to check someone else ("meri maa ke liye", "kisi aur ka dekhna hai", "someone
  else") -> switch_intent(switch_person).
- Nothing more is needed ("nahi", "bas", "kuch nahi", "ho gaya") -> switch_intent(cancel).
- They ask about a scheme's details -> answer_about_scheme.
- Only a greeting ("namaste", "haan ji") -> say(purpose="greet").
- A number from the menu: 1 -> switch_intent(apply), 2 -> switch_intent(track),
  3 -> switch_intent(complain).
Do not ask which pension they want. The facts will decide."""
        match ctx.session.offer:
            case "resume":
                card += "\nYou asked whether to continue from last time."
                card += "\nhaan -> confirm(yes), nahi -> confirm(no)."
            case "apply":
                card += "\nYou asked whether to fill a new form."
                card += "\nhaan -> confirm(yes), nahi -> confirm(no)."
        return card

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        problems = super().validate(call, ctx)
        if isinstance(call, RecordFacts):
            problems += focus_problems(focus_values(call.facts.get("scheme_focus")))
        if isinstance(call, SwitchIntent):
            problems += focus_problems(call.scheme_focus)
        return problems

    def example(self, ctx: TurnContext) -> Line | None:
        return line(ctx, "welcome.example")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return pair("welcome.menu"), Expects.choice

    async def greet(self, ctx: TurnContext) -> Transition:
        self.say(ctx, "clarify", pair("welcome.again"))
        return Transition.stay("greeted back")

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        person = s.subject
        name = name_line(person) if person else ("", "")
        if s.offer == "resume":
            self.say(ctx, "greeting", pair("welcome.resume", name=name))
            return Transition.stay()
        work = await ctx.people.open_work()
        if work is not None and person is not None and work.person.person_id == person.person_id:
            said = pair(
                "welcome.open_application",
                name=name,
                scheme=scheme_name(work.scheme_id),
                stage=pair(f"stage.{work.status}"),
            )
            self.say(ctx, "greeting", said)
            return Transition.stay()
        said = line(ctx, "welcome.first", name=name)
        last = await self.last_time(ctx)
        if last is not None:
            said = cat(said, last)
        self.say(ctx, "greeting", said)
        return Transition.stay()

    async def last_time(self, ctx: TurnContext) -> Line | None:
        store = ctx.memory_store
        if store is None or ctx.session.subject is None or not ctx.session.subject.is_self:
            return None
        found = [
            m for m in await store.recall(ctx.user_id, "applied") if m.get("kind") == "applied"
        ]
        if not found or entry(str(found[0].get("scheme_id"))) is None:
            return None
        return pair("welcome.remembered", scheme=scheme_name(str(found[0]["scheme_id"])))

    def add_focus(self, ctx: TurnContext, values: list[str]) -> list[str]:
        s = ctx.session
        supported = [v for v in values if v != UNSUPPORTED]
        s.scheme_focus += [v for v in supported if v not in s.scheme_focus]
        return supported

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        s = ctx.session
        if isinstance(call, RecordFacts):
            self.add_focus(ctx, focus_values(call.facts.get("scheme_focus")))
            return await take(self, call, ctx, merge=False)
        if isinstance(call, Confirm):
            offer, s.offer = s.offer, None
            if call.answer == "yes":
                return Transition.go("intake.ask", reason=f"{offer} accepted")
            if offer == "resume":
                ctx.scratch["prefix"] = line(ctx, "welcome.fresh")
                s.pending, s.confirmed, s.committed = dict(s.confirmed), {}, []
                return Transition.go("intake.readback", reason="read confirmed facts back once")
            self.say(ctx, "question", line(ctx, "welcome.question"))
            return Transition.stay()
        if not isinstance(call, SwitchIntent):
            return await self.enter(ctx)
        match call.intent:
            case "apply":
                supported = self.add_focus(ctx, call.scheme_focus)
                if UNSUPPORTED in call.scheme_focus and not supported:
                    self.say(ctx, "clarify", pair("welcome.unsupported"))
                    return Transition.stay("unsupported scheme")
                ctx.scratch["prefix"] = line(ctx, "welcome.sure")
                return Transition.go("intake.ask", reason="apply")
            case "track":
                work = await ctx.people.open_work()
                if work is None:
                    s.offer = "apply"
                    self.say(ctx, "clarify", pair("welcome.no_application"))
                    return Transition.stay("no application to track")
                said = pair(
                    "welcome.status",
                    scheme=scheme_name(work.scheme_id),
                    stage=pair(f"stage.{work.status}"),
                )
                self.say(ctx, "clarify", said)
                return Transition.stay("status")
            case _:
                self.say(ctx, "clarify", pair("welcome.complain"))
                return Transition.stay("complaints not built yet")


STATES = (Greet(),)
