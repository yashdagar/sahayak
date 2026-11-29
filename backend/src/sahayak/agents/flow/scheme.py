from typing import Any

from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.flow.result import results_for, why_not
from sahayak.agents.intake import scheme_ids
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import (
    benefit,
    documents,
    exclusive_group,
    nicknames,
    requires,
    short_name,
)
from sahayak.agents.session import Task
from sahayak.agents.speech import add_prefix, cat, line
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, join_pairs, pair
from sahayak.agents.tools import (
    AnswerAboutScheme,
    ChooseScheme,
    Confirm,
    Say,
    SwitchIntent,
    Tool,
)
from sahayak.eligibility.engine import Status

BOTH = "both"


def options_line(ids: list[str]) -> Line:
    parts = [
        pair("scheme.option", n=str(n), name=short_name(i), benefit=benefit(i))
        for n, i in enumerate(ids, start=1)
    ]
    return "। ".join(h for h, _ in parts), ". ".join(e for _, e in parts)


def exclusive(ids: list[str]) -> bool:
    groups = [g for i in ids if (g := exclusive_group(i)) is not None]
    return len(groups) != len(set(groups))


def recommend(ctx: TurnContext, ids: list[str]) -> tuple[str, Line]:
    proof = {r.scheme_id for r in results_for(ctx) if r.status == Status.missing_proof}
    best = min(ids, key=lambda i: (i in proof, len(documents(i)), ids.index(i)))
    name = short_name(best)
    others = [i for i in ids if i != best]
    if best not in proof and any(i in proof for i in others):
        return best, pair("scheme.recommend.no_proof", name=name)
    mine = {key for key, _ in documents(best)}
    extra = {key: label for i in others for key, label in documents(i) if key not in mine}
    if extra and all(len(documents(i)) > len(mine) for i in others):
        return best, pair(
            "scheme.recommend.fewer_docs", name=name, docs=join_pairs([*extra.values()])
        )
    return best, pair("scheme.recommend", name=name)


class Choose(FlowState):
    name = "scheme.choose"
    allowed_tools = (ChooseScheme, AnswerAboutScheme, SwitchIntent, Say)
    expects = Expects.choice

    def state_card(self, ctx: TurnContext) -> str:
        ids = ctx.session.scheme_options
        listed = "\n".join(
            f"{n} = {i} (also called: {', '.join(nicknames([i]).get(i, [])) or '-'})"
            for n, i in enumerate(ids, start=1)
        )
        others = sorted(scheme_ids() - set(ids))
        return f"""The user is choosing which form to fill in. The options:
{listed}
"pehla / ek / 1" -> choose_scheme(ordinal=1); "doosra / do / 2" -> choose_scheme(ordinal=2).
A name or nickname -> choose_scheme(scheme_id=<id>). Other schemes: {", ".join(others) or "none"}.
"Aap hi batao", "jo theek ho" -> choose_scheme(ordinal=0).
"Dono", "sab", "both" -> choose_scheme(scheme_id="{BOTH}").
A question about the schemes ("fark kya hai?") -> answer_about_scheme."""

    def validate(self, call: Tool, ctx: TurnContext) -> list[str]:
        if not isinstance(call, ChooseScheme):
            return super().validate(call, ctx)
        count = len(ctx.session.scheme_options)
        if call.ordinal is not None and call.ordinal > count:
            return [f"ordinal: there are only {count} options. Use 1 to {count}, or 0."]
        allowed = scheme_ids() | {BOTH}
        if call.scheme_id is not None and call.scheme_id not in allowed:
            return [f"scheme_id: use one of {', '.join(sorted(allowed))}."]
        return []

    def question_line(self, ctx: TurnContext) -> Line:
        return pair("scheme.choose", options=options_line(ctx.session.scheme_options))

    def after_answer_line(self, ctx: TurnContext) -> Line:
        return pair("scheme.choose.short")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        options = options_line(ctx.session.scheme_options)
        return pair("scheme.fallback", options=options), Expects.choice

    def action_call(self, action: dict[str, Any], ctx: TurnContext) -> Tool | None:
        ordinal = action.get("ordinal")
        if action.get("type") != "choose" or not isinstance(ordinal, int):
            return None
        if ordinal > len(ctx.session.scheme_options):
            return None
        return ChooseScheme(tool="choose_scheme", ordinal=ordinal)

    async def enter(self, ctx: TurnContext) -> Transition:
        ids = ctx.session.scheme_options
        note = pair("scheme.only_one") if exclusive(ids) else None
        items = [
            {"n": n, "hi": short_name(i)[0], "en": short_name(i)[1], "scheme_id": i}
            for n, i in enumerate(ids, start=1)
        ]
        self.say(ctx, "question", cat(note, self.question_line(ctx)), options=items)
        return Transition.stay()

    def pick(self, ctx: TurnContext, scheme_id: str) -> Transition:
        ctx.session.scheme_candidate = scheme_id
        return Transition.go("scheme.confirm", reason=f"chose {scheme_id}")

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if not isinstance(call, ChooseScheme):
            return await self.enter(ctx)
        s = ctx.session
        ids = s.scheme_options
        if call.ordinal == 0:
            best, why = recommend(ctx, ids)
            add_prefix(ctx, why)
            return self.pick(ctx, best)
        if call.ordinal is not None:
            return self.pick(ctx, ids[call.ordinal - 1])
        if call.scheme_id == BOTH:
            return await self.both(ctx)
        assert call.scheme_id is not None
        if call.scheme_id not in ids:
            return await self.not_an_option(ctx, call.scheme_id)
        return self.pick(ctx, call.scheme_id)

    async def both(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        ids = s.scheme_options
        if exclusive(ids):
            _, why = recommend(ctx, ids)
            said = cat(pair("scheme.only_one"), why, self.question_line(ctx))
            self.say(ctx, "clarify", said)
            return Transition.stay("only one of these")
        first, rest = ids[0], ids[1:]
        names = join_pairs([short_name(i) for i in rest])
        add_prefix(ctx, pair("scheme.one_at_a_time", first=short_name(first), rest=names))
        return self.pick(ctx, first)

    async def not_an_option(self, ctx: TurnContext, scheme_id: str) -> Transition:
        result = next((r for r in results_for(ctx) if r.scheme_id == scheme_id), None)
        reasons = why_not(result) if result is not None else []
        if not reasons:
            reasons = [pair("scheme.not_offered", name=short_name(scheme_id))]
        self.say(ctx, "clarify", cat(*reasons, self.question_line(ctx)))
        return Transition.stay("not an option")


class ConfirmScheme(FlowState):
    name = "scheme.confirm"
    allowed_tools = (Confirm, AnswerAboutScheme, SwitchIntent, Say)
    expects = Expects.yes_no

    def state_card(self, ctx: TurnContext) -> str:
        return f"""You asked whether to fill in the form for {ctx.session.scheme_candidate}.
haan / bharo / theek hai -> confirm(answer="yes"). nahi -> confirm(answer="no").
A yes with a question ("haan, kitne din mein milega?") -> confirm(answer="yes").
"Abhi nahi, baad mein" -> switch_intent(intent="pause")."""

    def question_line(self, ctx: TurnContext) -> Line:
        scheme = ctx.session.scheme_candidate or ""
        return pair("scheme.confirm", name=short_name(scheme), benefit=benefit(scheme))

    def after_answer_line(self, ctx: TurnContext) -> Line:
        return pair("scheme.confirm.short")

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "fallback.yes_no"), Expects.yes_no

    async def enter(self, ctx: TurnContext) -> Transition:
        if ctx.session.scheme_candidate is None:
            return Transition.go("elig.result", reason="no scheme to confirm")
        self.say(ctx, "question", self.question_line(ctx))
        return Transition.stay()

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        if not isinstance(call, Confirm):
            return await self.enter(ctx)
        s = ctx.session
        scheme = s.scheme_candidate
        assert scheme is not None
        if call.answer == "yes":
            s.chosen_scheme, s.plan_step = scheme, None
            s.tasks = [Task(scheme_id=scheme, status="active")] + [
                t for t in s.tasks if t.scheme_id != scheme and t.status != "active"
            ]
            ctx.emit("scheme.chosen", scheme_id=scheme)
            if requires(scheme):
                return Transition.go("plan.prerequisites", reason="needs another scheme first")
            return Transition.go("form.start", reason="confirmed")
        s.scheme_options = [i for i in s.scheme_options if i != scheme]
        s.tasks = [t for t in s.tasks if t.scheme_id != scheme]
        s.scheme_candidate = None
        if len(s.scheme_options) > 1:
            return Transition.go("scheme.choose", reason="another option")
        if s.scheme_options:
            s.scheme_candidate = s.scheme_options[0]
            return await self.enter(ctx)
        self.say(ctx, "result", line(ctx, "end"), expects=Expects.open)
        return Transition.wait_for_user("done", reason="no scheme chosen")


STATES = (Choose(), ConfirmScheme())
