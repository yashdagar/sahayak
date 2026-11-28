"""Interim ELIG.RESULT: runs the rules engine on confirmed facts only and ends the conversation.

The full ELIG.RESULT, SCHEME.CHOOSE and SCHEME.CONFIRM states replace it.
"""

from sahayak.agents.context import TurnContext
from sahayak.agents.intake import candidates
from sahayak.agents.pipeline import Expects
from sahayak.agents.speech import cat, line, speak
from sahayak.agents.states import AgentState, Transition
from sahayak.agents.templates import Line, join_pairs, pair
from sahayak.eligibility.engine import Status, closest_scheme, evaluate, profile_from_facts


class Result(AgentState):
    name = "elig.result"

    async def handle(self, ctx: TurnContext) -> Transition:
        s = ctx.session
        schemes = candidates(s.scheme_focus)
        if not schemes:
            speak(ctx, self.name, "result", pair("result.form_later"), Expects.open.value)
            return Transition.wait_for_user("done", reason="no rules to run")
        results = evaluate(profile_from_facts(s.confirmed), schemes)
        closest = closest_scheme(results)
        ctx.emit(
            "eligibility.result",
            results=[r.model_dump(mode="json") for r in results],
            closest_scheme_id=closest.scheme_id if closest else None,
        )
        eligible = [r for r in results if r.status == Status.eligible]
        needs_proof = [r for r in results if r.status == Status.missing_proof]
        parts: list[Line] = []
        if eligible:
            names = join_pairs([(r.name_hi, r.name_en) for r in eligible])
            parts.append(line(ctx, "result.eligible", names=names))
            if any(r.choose_one_of for r in eligible):
                parts.append(pair("result.choose_one"))
        for r in needs_proof:
            docs = join_pairs([(m.document_hi, m.document_en) for m in r.missing])
            parts.append(pair("result.needs", name=(r.name_hi, r.name_en), docs=docs))
        if not eligible and not needs_proof:
            parts.append(line(ctx, "result.none"))
            if closest and closest.failed:
                reason = closest.failed[0]
                parts.append(
                    pair(
                        "result.closest",
                        name=(closest.name_hi, closest.name_en),
                        reason=(reason.hi, reason.en),
                    )
                )
        speak(ctx, self.name, "result", cat(*parts), Expects.open.value)
        return Transition.wait_for_user("done", reason="result given")
