from typing import Any

from sahayak.agents.context import TurnContext
from sahayak.agents.session import Spoken, app_facts, app_profile
from sahayak.agents.templates import Line, Value, pair

REMEMBERED = frozenset({"greeting", "question", "readback"})


def line(ctx: TurnContext, key: str, **values: Value) -> Line:
    s = ctx.session
    return pair(key, other=s.other, female=s.female, **values)


def cat(*parts: Line | None) -> Line:
    shown = [p for p in parts if p is not None]
    return " ".join(hi for hi, _ in shown), " ".join(en for _, en in shown)


def add_prefix(ctx: TurnContext, *parts: Line | None) -> None:
    """Said before the next line spoken this turn, after any prefix already waiting."""
    if any(p is not None for p in parts):
        ctx.scratch["prefix"] = cat(ctx.scratch.pop("prefix", None), *parts)


def speak(
    ctx: TurnContext,
    state: str,
    kind: str,
    said: Line,
    expects: str,
    *,
    field: str | None = None,
    **extra: Any,
) -> None:
    hi, en = said
    prefix: Line | None = ctx.scratch.pop("prefix", None)
    if kind in REMEMBERED:
        ctx.session.last = Spoken(kind=kind, hi=hi, en=en, expects=expects, field=field)
    if prefix is not None:
        hi, en = f"{prefix[0]} {hi}", f"{prefix[1]} {en}"
    payload: dict[str, Any] = {"kind": kind, "hi": hi, "en": en, "expects": expects, "state": state}
    if field is not None:
        payload["field"] = field
    ctx.emit("agent.speaking", **payload, **extra)


def profile_changed(ctx: TurnContext) -> None:
    s = ctx.session
    ctx.emit(
        "profile.updated",
        profile=app_profile(s),
        pending=app_facts(s.pending),
        unknown=list(app_facts(dict.fromkeys(s.unknown))),
    )
