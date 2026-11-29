from sahayak.agents.context import TurnContext
from sahayak.agents.guards import know_guard
from sahayak.agents.intake import candidates, scheme_ids
from sahayak.agents.schemes import benefit, documents, exclusive_group, office, short_name
from sahayak.agents.speech import line
from sahayak.agents.templates import Line, join_pairs, pair
from sahayak.agents.tools import AnswerAboutScheme
from sahayak.eligibility.engine import SchemeResult, Status, evaluate, profile_from_facts
from sahayak.knowledge.retrieve import retrieve, section


def results(ctx: TurnContext) -> list[SchemeResult]:
    s = ctx.session
    return evaluate(profile_from_facts(s.confirmed), candidates(s.scheme_focus))


def asked_about(call: AnswerAboutScheme, found: list[SchemeResult]) -> list[str]:
    if call.scheme_id in scheme_ids():
        return [call.scheme_id]
    open_ = [r.scheme_id for r in found if r.status != Status.not_eligible]
    return open_ or [r.scheme_id for r in found]


def can_apply(ctx: TurnContext, result: SchemeResult) -> Line:
    name = short_name(result.scheme_id)
    if result.status == Status.eligible:
        return line(ctx, "know.can_apply", name=name)
    if result.failed:
        reasons = join_pairs([(r.hi, r.en) for r in result.failed])
        return line(ctx, "know.cannot", name=name, reasons=reasons)
    docs = join_pairs([(m.document_hi, m.document_en) for m in result.missing])
    return line(ctx, "know.needs", name=name, docs=docs)


def both(ctx: TurnContext, ids: list[str], found: list[SchemeResult]) -> Line:
    pool = ids if len(ids) > 1 else [r.scheme_id for r in found]
    groups: dict[str, list[str]] = {}
    for i in pool:
        group = exclusive_group(i)
        if group:
            groups.setdefault(group, []).append(i)
    shared = next((g for g in groups.values() if len(g) > 1), None)
    if shared is None:
        return line(ctx, "know.both_fine")
    names = join_pairs([short_name(i) for i in shared])
    return line(ctx, "know.only_one", names=names)


def which_better(ctx: TurnContext, found: list[SchemeResult]) -> Line:
    from sahayak.agents.flow.scheme import recommend

    fits = [r.scheme_id for r in found if r.status != Status.not_eligible]
    if not ctx.session.confirmed:
        return line(ctx, "know.need_details")
    if not fits:
        return line(ctx, "know.none_fit")
    if len(fits) == 1:
        return line(ctx, "know.only_option", name=short_name(fits[0]))
    _, why = recommend(ctx, fits)
    return why


def answer(call: AnswerAboutScheme, ctx: TurnContext) -> Line:
    found = results(ctx)
    ids = asked_about(call, found)
    by_id = {r.scheme_id: r for r in found}
    match call.topic:
        case "which_better":
            return which_better(ctx, found)
        case "both":
            return both(ctx, ids, found)
        case "eligibility":
            if not ctx.session.confirmed:
                return line(ctx, "know.need_details")
            parts = [can_apply(ctx, by_id[i]) for i in ids if i in by_id]
            return join_lines(parts) if parts else line(ctx, "know.unavailable")
        case "benefit":
            packed = [x for i in ids if (x := section(i, "benefit")) is not None]
            if packed:
                return join_lines([x.line for x in packed])
            return join_lines(
                [pair("know.benefit", name=short_name(i), benefit=benefit(i)) for i in ids]
            )
        case "documents":
            docs = [
                pair(
                    "know.documents",
                    name=short_name(i),
                    docs=join_pairs([label for _, label in documents(i)]),
                )
                for i in ids
                if documents(i)
            ]
            return join_lines(docs) if docs else line(ctx, "know.unavailable")
        case "office":
            places = [
                pair("know.office", name=short_name(i), office=office(i))
                for i in ids
                if office(i)[0]
            ]
            return join_lines(places) if places else line(ctx, "know.unavailable")
    if call.topic == "other":
        return from_knowledge(ctx, call, ids)
    return line(ctx, "know.unavailable")


def from_knowledge(ctx: TurnContext, call: AnswerAboutScheme, ids: list[str]) -> Line:
    found = [s for i in ids if (s := retrieve(i, call.question)) is not None]
    if not found:
        ctx.emit("scheme.answered.not_in_kb", scheme_id=call.scheme_id)
        where = office(ids[0]) if ids else ("", "")
        if where[0]:
            return pair("know.not_in_kb", office=where)
        return line(ctx, "know.unavailable")
    hi = " ".join(s.hi for s in found)
    en = " ".join(s.en for s in found)
    problems = know_guard(en, " ".join(s.en for s in found))
    if problems:
        ctx.emit("guard.rejected", state="know", problems=problems)
        return line(ctx, "know.unavailable")
    return hi, en


def join_lines(parts: list[Line]) -> Line:
    return " ".join(hi for hi, _ in parts), " ".join(en for _, en in parts)
