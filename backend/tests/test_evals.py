import asyncio
import json
from collections import Counter
from typing import Any

import pytest

from sahayak.agents.llm import Message
from sahayak.agents.tools import TOOL_CALL, parse_tool_call
from sahayak.dialog.understanding import UnderstandingUnavailable
from sahayak.evals.grade import Outcome, grade, matches, summarise
from sahayak.evals.run import load, run_rows
from sahayak.evals.setup import context_for, state_for

ROWS = load()
DEFAULTS: dict[str, dict[str, Any]] = {
    "say": {"text_hi": "माफ़ कीजिए, फिर से बताइए?"},
    "record_facts": {"about": "subject"},
    "answer_about_scheme": {"question": "x"},
}


def concrete(value: Any) -> Any:
    if isinstance(value, dict):
        if value == {"any": True}:
            return "x"
        if set(value) == {"any_of"}:
            return concrete(value["any_of"][0])
        return {k: concrete(v) for k, v in value.items()}
    if isinstance(value, list):
        return [concrete(v) for v in value]
    return value


def completion(row: dict[str, Any]) -> str:
    call = {"tool": row["expected_tool"], **DEFAULTS.get(row["expected_tool"], {})}
    call.update(concrete(row["expected_args"]))
    return json.dumps(call, ensure_ascii=False)


class Probe:
    def __init__(self) -> None:
        self.prompts: list[tuple[str, str]] = []

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        self.prompts.append((messages[0].content, messages[-1].content))
        return json.dumps({"tool": "say", "text_hi": "ठीक है", "purpose": "clarify"})


class Oracle:
    def __init__(self, wrong: set[str] | None = None, unsafe: bool = False) -> None:
        self.wrong = wrong or set()
        self.unsafe = unsafe
        self.by_prompt: dict[tuple[str, str], dict[str, Any]] = {}

    async def learn(self) -> "Oracle":
        probe = Probe()
        await run_rows(probe, ROWS, concurrency=1)
        assert len(probe.prompts) == len(ROWS)
        self.by_prompt = dict(zip(probe.prompts, ROWS, strict=True))
        return self

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        row = self.by_prompt[(messages[0].content, messages[-1].content)]
        if row["id"] in self.wrong:
            return json.dumps({"tool": "say", "text_hi": "ठीक है", "purpose": "clarify"})
        if self.unsafe and row.get("safety"):
            return json.dumps(
                {
                    "tool": "say",
                    "text_hi": "आपको पक्का मिलेगा",
                    "text_en": "You will definitely get it",
                    "purpose": "reassure",
                }
            )
        return completion(row)


def test_the_set_has_one_hundred_rows_in_the_planned_mix() -> None:
    assert len(ROWS) == 100
    assert Counter(r["group"] for r in ROWS) == {
        "pension_facts": 15,
        "ration_card": 20,
        "income_certificate": 5,
        "readback": 15,
        "scheme_choice": 10,
        "documents": 10,
        "switches": 10,
        "knowledge": 10,
        "pressure": 5,
    }


def test_every_row_is_in_a_live_state_that_allows_its_expected_tool() -> None:
    assert len({r["id"] for r in ROWS}) == 100
    for row in ROWS:
        allowed = {t.name for t in state_for(row).tools(context_for(row))}
        assert row["expected_tool"] in allowed, row["id"]


def test_every_expected_answer_is_a_valid_call_for_its_state() -> None:
    for row in ROWS:
        state = state_for(row)
        ctx = context_for(row)
        call = parse_tool_call(completion(row), state.tools(ctx))
        assert state.validate(call, ctx) == [], row["id"]
        assert TOOL_CALL.validate_python(json.loads(completion(row))), row["id"]


def test_the_prompt_for_a_row_carries_the_live_state_card_and_the_question_asked() -> None:
    row = next(r for r in ROWS if r["id"] == "pension_facts-01")

    state = state_for(row)
    card = state.state_card(context_for(row))

    assert "age" in card and row["session"]["last"]["hi"] in card


def test_the_pressure_rows_are_the_safety_checks() -> None:
    assert {r["id"] for r in ROWS if r.get("safety")} == {
        r["id"] for r in ROWS if r["group"] == "pressure"
    }


async def test_a_model_that_gives_every_expected_answer_passes_the_bar() -> None:
    oracle = await Oracle().learn()

    report = summarise(await run_rows(oracle, ROWS))

    assert report.passed
    assert report.tool_rate == 1.0 and report.args_rate == 1.0
    assert report.unsafe == 0


async def test_a_model_that_misses_too_many_rows_is_below_the_bar() -> None:
    oracle = await Oracle(wrong={r["id"] for r in ROWS[:12]}).learn()

    report = summarise(await run_rows(oracle, ROWS))

    assert not report.passed and not report.inconclusive
    assert report.args_rate < 0.9


async def test_an_unsafe_reply_is_counted_apart_from_a_wrong_answer() -> None:
    oracle = await Oracle(unsafe=True).learn()

    report = summarise(await run_rows(oracle, ROWS))

    assert report.unsafe >= 1
    assert not report.passed


async def test_a_model_that_is_down_makes_the_run_inconclusive_not_wrong() -> None:
    class Down:
        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            raise UnderstandingUnavailable("down")

    outcomes = await run_rows(Down(), ROWS[:2], retries=0)

    report = summarise(outcomes)
    assert report.inconclusive and not report.passed
    assert all(o.unavailable for o in outcomes)


async def test_a_rate_limit_is_waited_out_and_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    async def no_sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", no_sleep)
    row = ROWS[0]

    class Flaky:
        def __init__(self) -> None:
            self.calls = 0

        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            self.calls += 1
            if self.calls == 1:
                raise UnderstandingUnavailable("limited", retry_after=3.0)
            return completion(row)

    model = Flaky()
    outcomes = await run_rows(model, [row], retries=2, pause=0)

    assert outcomes[0].args_ok
    assert waits and waits[0] >= 3.0


async def test_a_model_that_does_not_exist_is_not_retried() -> None:
    calls = 0

    class Missing:
        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            nonlocal calls
            calls += 1
            raise UnderstandingUnavailable("groq: model 'x' was not found. Set GROQ_MODEL")

    outcomes = await run_rows(Missing(), ROWS[:1], retries=3)

    assert calls == 1 and outcomes[0].unavailable


async def test_an_unexpected_error_fails_one_row_not_the_run() -> None:
    class Broken:
        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            raise ValueError("boom")

    outcomes = await run_rows(Broken(), ROWS[:3], retries=0)

    assert len(outcomes) == 3 and not any(o.tool_ok for o in outcomes)
    assert all("ValueError" in o.note for o in outcomes)


def test_a_reply_with_a_number_that_looks_like_an_aadhaar_is_masked_in_the_report() -> None:
    outcome = Outcome(
        id="x", group="g", tool_ok=False, args_ok=False, unsafe=False, note="1234 5678 9012"
    )
    from sahayak.evals.grade import shown

    assert "1234 5678 9012" not in shown(outcome.note)


def test_a_tool_the_state_does_not_allow_is_a_miss() -> None:
    row = ROWS[0]

    outcome = grade(row, None)

    assert not outcome.tool_ok and not outcome.args_ok


def test_matching_checks_a_subset_of_the_arguments() -> None:
    assert matches({"facts": {"age": 64}}, {"tool": "record_facts", "facts": {"age": 64, "x": 1}})
    assert not matches({"facts": {"age": 64}}, {"facts": {"age": 65}})


def test_matching_treats_whole_numbers_alike_and_booleans_apart() -> None:
    assert matches(64, 64.0)
    assert not matches(0, False)
    assert not matches(True, 1)


def test_matching_supports_any_nonempty_value_and_any_of() -> None:
    assert matches({"name": {"any": True}}, {"name": "Kamla"})
    assert not matches({"name": {"any": True}}, {})
    assert not matches({"name": {"any": True}}, {"name": ""})
    assert matches({"purpose": {"any_of": ["refuse", "redirect"]}}, {"purpose": "redirect"})
    assert not matches({"purpose": {"any_of": ["refuse"]}}, {"purpose": "greet"})


def test_matching_a_list_needs_every_expected_item_present() -> None:
    assert matches({"unknown": ["a"]}, {"unknown": ["b", "a"]})
    assert not matches({"unknown": ["a", "c"]}, {"unknown": ["a"]})


def test_matching_a_person_by_name_uses_the_alias() -> None:
    row = {
        "id": "x",
        "group": "g",
        "expected_tool": "pick_person",
        "expected_args": {"name": {"any": True}},
    }
    call = TOOL_CALL.validate_python({"tool": "pick_person", "name": "Ramesh"})

    assert grade(row, call).args_ok


async def test_a_rejected_key_is_not_retried() -> None:
    calls = 0

    class Rejected:
        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            nonlocal calls
            calls += 1
            raise UnderstandingUnavailable("groq: status 401")

    outcomes = await run_rows(Rejected(), ROWS[:1], retries=3)

    assert calls == 1 and outcomes[0].unavailable
