from sahayak.agents.context import TurnContext
from sahayak.agents.flow.base import FlowState
from sahayak.agents.intake import candidates, rule_schemes, scheme_ids
from sahayak.agents.pipeline import Expects
from sahayak.agents.schemes import proven_by, scheme_name, short_name, source_site
from sahayak.agents.speech import add_prefix, cat, line
from sahayak.agents.states import Transition
from sahayak.agents.templates import Line, join_pairs, pair
from sahayak.agents.tools import AnswerAboutScheme, Say, SwitchIntent, Tool
from sahayak.eligibility.engine import (
    SchemeResult,
    Status,
    catalog_key,
    closest_scheme,
    evaluate,
    profile_from_facts,
)

AGE = "age"
INCOME = "annual_income"


def results_for(ctx: TurnContext) -> list[SchemeResult]:
    schemes = candidates(ctx.session.scheme_focus)
    return evaluate(profile_from_facts(ctx.session.confirmed), schemes) if schemes else []


def prover_of(result: SchemeResult) -> str | None:
    if result.status != Status.missing_proof:
        return None
    return proven_by(catalog_key(m.field) for m in result.missing)


def options_for(ctx: TurnContext, results: list[SchemeResult]) -> list[str]:
    ids = [r.scheme_id for r in results if r.status == Status.eligible or prover_of(r)]
    engine = rule_schemes()
    asked = [i for i in ctx.session.scheme_focus if i in scheme_ids() and i not in engine]
    return ids + [i for i in asked if i not in ids]


def why_not(result: SchemeResult) -> list[Line]:
    name = scheme_name(result.scheme_id)
    lines = [pair("result.why", name=name, reason=(r.hi, r.en)) for r in result.failed]
    if not result.failed and result.missing:
        docs = join_pairs([(m.document_hi, m.document_en) for m in result.missing])
        lines.append(pair("result.needs", name=name, docs=docs))
    return lines


def not_yet(ctx: TurnContext, result: SchemeResult) -> Line | None:
    age = ctx.session.confirmed.get(AGE)
    if not isinstance(age, int) or [r.field for r in result.failed] != [AGE]:
        return None
    scheme = rule_schemes().get(result.scheme_id)
    limits = [
        c.value
        for c in (scheme.conditions if scheme else ())
        if c.field == AGE and c.op == "gte" and isinstance(c.value, int) and age < c.value
    ]
    if not limits:
        return None
    return line(
        ctx, "result.not_yet", age=age, limit=max(limits), name=short_name(result.scheme_id)
    )


def income_estimate(results: list[SchemeResult]) -> Line | None:
    if not any(r.field == INCOME for result in results for r in result.failed):
        return None
    prover = proven_by([INCOME])
    return pair("result.income_estimate", doc=short_name(prover)) if prover else None


class Result(FlowState):
    name = "elig.result"
    allowed_tools = (AnswerAboutScheme, SwitchIntent, Say)
    card = """You told the user they cannot apply for these schemes right now, and why.
"Kyun?", "aisa kyun", "mujhe kyun nahi", or they disagree ("galat hai", "mujhe milni chahiye")
-> answer_about_scheme(scheme_id=<the scheme they mean>, question=<their words>).
Anything else ("theek hai", "bas", "dhanyavaad") -> say(purpose="clarify")."""

    def fallback(self, ctx: TurnContext) -> tuple[Line, Expects]:
        return line(ctx, "result.ask_more"), Expects.open

    async def enter(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        from_certificate = s.plan_step == "certificate"
        s.scheme_options, s.scheme_candidate, s.plan_step = [], None, None
        results = results_for(ctx)
        if results:
            closest = closest_scheme(results)
            ctx.emit(
                "eligibility.result",
                results=[r.model_dump(mode="json") for r in results],
                closest_scheme_id=closest.scheme_id if closest else None,
            )
        chosen = next((r for r in results if r.scheme_id == s.chosen_scheme), None)
        if from_certificate and chosen is not None and chosen.status == Status.eligible:
            return Transition.go("form.start", reason="the certificate settles it")
        s.chosen_scheme = None
        s.tasks = [t for t in s.tasks if t.status != "active"] if from_certificate else s.tasks
        options = options_for(ctx, results)
        if options:
            if from_certificate and chosen is not None:
                add_prefix(ctx, *why_not(chosen))
            return self.offer(ctx, results, options)
        if any(r.status == Status.missing_proof for r in results):
            needs = [said for r in results if not r.failed for said in why_not(r)]
            return self.to_welcome(ctx, cat(*needs))
        self.say(ctx, "result", self.none_line(ctx, results), expects=Expects.open)
        return Transition.stay("nothing to apply for")

    def offer(
        self, ctx: TurnContext, results: list[SchemeResult], options: list[str]
    ) -> Transition:
        s = ctx.session
        s.scheme_options = options
        eligible = [r for r in results if r.status == Status.eligible]
        parts: list[Line | None] = []
        if len(options) > 1 and eligible:
            names = join_pairs([short_name(r.scheme_id) for r in eligible])
            parts.append(line(ctx, "result.eligible", names=names))
        named = set(ctx.scratch.pop("named_unknown", []))
        provable: dict[str, list[Line]] = {}
        for r in results:
            prover = prover_of(r)
            if prover is not None and not {catalog_key(m.field) for m in r.missing} <= named:
                provable.setdefault(prover, []).append(short_name(r.scheme_id))
        for prover, waiting in provable.items():
            parts.append(
                pair("result.needs_proof", name=join_pairs(waiting), docs=short_name(prover))
            )
        add_prefix(ctx, *parts)
        if len(options) == 1:
            s.scheme_candidate = options[0]
            return Transition.go("scheme.confirm", reason="one scheme fits")
        return Transition.go("scheme.choose", reason="several schemes fit")

    def none_line(self, ctx: TurnContext, results: list[SchemeResult]) -> Line:
        parts: list[Line | None] = [line(ctx, "result.none")]
        later = [n for r in results if (n := not_yet(ctx, r)) is not None]
        closest = closest_scheme(results)
        if later:
            parts += later
        elif closest is not None and closest.failed:
            reason = closest.failed[0]
            name = (closest.name_hi, closest.name_en)
            parts.append(pair("result.closest", name=name, reason=(reason.hi, reason.en)))
        parts += [income_estimate(results), line(ctx, "result.ask_more")]
        return cat(*parts)

    async def explain(self, ctx: TurnContext) -> Transition:
        results = [r for r in results_for(ctx) if r.status != Status.eligible]
        reasons = [said for r in results for said in why_not(r)]
        closest = closest_scheme(results) or (results[0] if results else None)
        site = source_site(closest.scheme_id) if closest else ""
        self.say(
            ctx, "result", cat(*reasons, pair("result.source", site=site)), expects=Expects.open
        )
        return Transition.stay("reasons repeated")

    def to_welcome(self, ctx: TurnContext, said: Line | None = None) -> Transition:
        self.say(
            ctx,
            "question",
            cat(said, line(ctx, "result.someone_else")),
            expects=Expects.open,
        )
        return Transition.wait_for_user("welcome.greet", reason="back to the welcome")

    def finish(self, ctx: TurnContext) -> Transition:
        return self.to_welcome(ctx)

    async def intercept(self, call: Tool, ctx: TurnContext) -> Transition | None:
        if isinstance(call, AnswerAboutScheme):
            if call.topic in ("eligibility", "other"):
                return await self.explain(ctx)
            return await self.answer(call, ctx)
        if isinstance(call, Say) and call.purpose in ("clarify", "redirect"):
            return self.finish(ctx)
        return await super().intercept(call, ctx)

    async def apply(self, call: Tool, ctx: TurnContext) -> Transition:
        return self.finish(ctx)
