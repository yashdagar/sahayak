from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.flow.result import results_for
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import has_form, office, requires, short_name
from sahayak.agents.session import Session, Task
from sahayak.agents.speech import add_prefix, cat, line, speak
from sahayak.agents.states import AgentState, Transition
from sahayak.agents.templates import Line, pair
from sahayak.agents.tools import AnswerAboutScheme, Confirm, Say, Tool
from sahayak.eligibility.engine import Status, catalog_key
from sahayak.forms.flow import FlowError


def needed(s: Session) -> str | None:
    if s.chosen_scheme is None:
        return None
    return next((r for r in requires(s.chosen_scheme) if has_form(r)), None)


def plan_values(s: Session, need: str) -> dict[str, Line]:
    assert s.chosen_scheme is not None
    return {"name": short_name(s.chosen_scheme), "doc": short_name(need), "office": office(need)}


class Prerequisites(FlowState):
    name = "plan.prerequisites"
    allowed_tools = (Confirm, AnswerAboutScheme, Say)
    expects = Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        s = ctx.session
        need = needed(s) or ""
        if s.plan_step == "plan":
            return f"""You proposed applying for {need} first, then {s.chosen_scheme}.
haan / theek hai -> confirm(answer="yes").
nahi / baad mein khud banwaungi -> confirm(answer="no")."""
        return f"""You asked whether the user already has the {need} that {s.chosen_scheme} needs.
haan / hai / ban chuka hai -> confirm(answer="yes"). nahi / nahi hai -> confirm(answer="no")."""

    def question_line(self, ctx: TurnContext) -> Line:
        s = ctx.session
        need = needed(s)
        if need is None:
            return s.last.hi, s.last.en
        key = "plan.order" if s.plan_step == "plan" else "plan.have"
        return line(ctx, key, **plan_values(s, need))

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        if needed(s) is None:
            return Transition.go("form.start", reason="nothing needed first")
        s.plan_step = s.plan_step or "have"
        self.say(ctx, "question", self.question_line(ctx))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        s = ctx.session
        need = needed(s)
        if need is None or s.chosen_scheme is None:
            return Transition.go("form.start", reason="nothing needed first")
        if s.plan_step != "plan":
            if call.answer == "yes":
                return self.has_certificate(ctx, need)
            s.plan_step = "plan"
            return await self.enter(ctx)
        chosen = s.chosen_scheme
        rest = [t for t in s.tasks if t.scheme_id not in (chosen, need)]
        if call.answer == "yes":
            s.plan_step = None
            s.tasks = [
                Task(scheme_id=need, status="active"),
                Task(scheme_id=chosen, status="waiting", waiting_for=need),
                *rest,
            ]
            ctx.emit("plan.updated", tasks=[t.model_dump() for t in s.tasks])
            return Transition.go("form.start", reason="certificate first")
        s.tasks = [Task(scheme_id=chosen, status="parked", waiting_for=need), *rest]
        ctx.emit("plan.updated", tasks=[t.model_dump() for t in s.tasks])
        s.plan_step, s.return_to = "have", self.name
        self.say(
            ctx, "paused", line(ctx, "plan.parked", **plan_values(s, need)), expects=Expects.open
        )
        return Transition.wait_for_user("paused", reason="the user gets the certificate")

    def has_certificate(self, ctx: TurnContext, need: str) -> Transition:
        s = ctx.session
        s.plan_step = None
        result = next((r for r in results_for(ctx) if r.scheme_id == s.chosen_scheme), None)
        if result is None or result.status != Status.missing_proof:
            return Transition.go("form.start", reason="has the certificate")
        key = catalog_key(result.missing[0].field)
        s.plan_step = "certificate"
        s.unknown = [k for k in s.unknown if k != key]
        add_prefix(ctx, pair("plan.read_certificate", doc=short_name(need)))
        ctx.scratch["ask"] = key
        return Transition.go("intake.ask", reason="read the value on the certificate")


class FormStart(AgentState):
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
        person = s.subject
        applicant = (person.name_en or person.name_hi or "") if person else ""
        try:
            events = await ctx.applications.start(scheme, s.confirmed, applicant)
        except FlowError as exc:
            said = pair("form.not_opened", reason=(exc.hi, exc.en))
            speak(ctx, self.name, "result", said, Expects.open.value)
            return Transition.wait_for_user("done", reason="application not opened")
        for event in events:
            ctx.emit(event.type, **event.payload)
        waiting = [
            line(
                ctx,
                "plan.wait",
                doc=short_name(t.waiting_for),
                office=office(t.waiting_for),
                name=short_name(t.scheme_id),
            )
            for t in s.tasks
            if t.status == "waiting" and t.waiting_for == scheme
        ]
        said = cat(line(ctx, "form.opened", name=short_name(scheme)), *waiting)
        speak(ctx, self.name, "form", said, Expects.open.value)
        return Transition.wait_for_user("done", reason="application opened")


STATES = (Prerequisites(), FormStart())
