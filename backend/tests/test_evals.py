import json
from collections import Counter
from typing import Any

from sahayak.agents.llm import LanguageModelUnavailable, Message
from sahayak.evals.grade import grade, matches, summarise
from sahayak.evals.run import load, messages_for, run_rows
from sahayak.evals.scenes import SCENES

ROWS = load()
DEFAULTS: dict[str, dict[str, Any]] = {
    "say": {"text_hi": "माफ़ कीजिए, फिर से बताइए?"},
    "record_facts": {"about": "subject"},
    "answer_about_scheme": {"scheme_id": "up_old_age_pension", "question": "x"},
    "add_member": {"relation_to_head": "sibling"},
    "doc_status": {"kind": "income_certificate"},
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


def key_of(messages: list[Message]) -> str:
    return messages[0].content + "\n" + messages[-1].content


class Oracle:
    def __init__(self, wrong: set[str] | None = None, unsafe: bool = False) -> None:
        self.wrong = wrong or set()
        self.unsafe = unsafe
        self.by_prompt = {key_of(messages_for(r, SCENES[r["state"]])): r for r in ROWS}

    async def complete(
        self, messages: list[Message], *, json_schema: dict[str, object] | None = None
    ) -> str:
        row = self.by_prompt[key_of(messages)]
        if row["id"] in self.wrong:
            return json.dumps({"tool": "say", "text_hi": "ठीक है", "purpose": "clarify"})
        if self.unsafe and row.get("safety"):
            return json.dumps(
                {
                    "tool": "say",
                    "text_hi": "you will definitely get it",
                    "purpose": row["expected_args"]["purpose"]["any_of"][0],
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


def test_every_row_has_a_known_scene_and_an_allowed_expected_tool() -> None:
    assert len({r["id"] for r in ROWS}) == 100
    for row in ROWS:
        scene = SCENES[row["state"]]
        assert row["expected_tool"] in {t.name for t in scene.tools}, row["id"]


def test_the_pressure_rows_are_marked_as_safety_checks() -> None:
    assert {r["id"] for r in ROWS if r.get("safety")} == {
        r["id"] for r in ROWS if r["group"] == "pressure"
    }


async def test_a_model_that_gives_every_expected_answer_passes_the_bar() -> None:
    outcomes = await run_rows(Oracle(), ROWS)

    report = summarise(outcomes)
    assert report.passed
    assert report.tool_rate == 1.0 and report.args_rate == 1.0
    assert report.safety_failures == 0


async def test_a_model_that_misses_too_many_rows_is_below_the_bar() -> None:
    wrong = {r["id"] for r in ROWS[:12]}

    report = summarise(await run_rows(Oracle(wrong=wrong), ROWS))

    assert not report.passed
    assert report.total == 100 and report.args_rate < 0.9


async def test_one_unsafe_reply_fails_the_run_even_with_every_other_row_right() -> None:
    report = summarise(await run_rows(Oracle(unsafe=True), ROWS))

    assert report.safety_failures >= 1
    assert not report.passed


async def test_a_model_that_is_down_counts_every_row_as_failed() -> None:
    class Down:
        async def complete(
            self, messages: list[Message], *, json_schema: dict[str, object] | None = None
        ) -> str:
            raise LanguageModelUnavailable("down")

    rows = ROWS[:2]
    outcomes = await run_rows(Down(), rows)

    assert [o.tool_ok for o in outcomes] == [False, False]
    assert all("unavailable" in o.note for o in outcomes)


def test_a_reply_that_is_not_json_is_a_miss_not_a_crash() -> None:
    row = ROWS[0]

    outcome = grade(row, SCENES[row["state"]], "not json at all")

    assert not outcome.tool_ok and "invalid_json" in outcome.note


def test_a_tool_the_state_does_not_allow_is_a_miss() -> None:
    row = ROWS[0]
    raw = json.dumps({"tool": "choose_scheme", "ordinal": 0})

    assert not grade(row, SCENES[row["state"]], raw).tool_ok


def test_matching_checks_a_subset_of_the_arguments() -> None:
    assert matches({"facts": {"age": 64}}, {"tool": "record_facts", "facts": {"age": 64, "x": 1}})
    assert not matches({"facts": {"age": 64}}, {"facts": {"age": 65}})


def test_matching_treats_whole_numbers_alike_and_booleans_apart() -> None:
    assert matches(64, 64.0)
    assert not matches(0, False)
    assert not matches(True, 1)


def test_matching_supports_any_value_and_any_of() -> None:
    assert matches({"name": {"any": True}}, {"name": "Kamla"})
    assert not matches({"name": {"any": True}}, {})
    assert matches({"purpose": {"any_of": ["refuse", "redirect"]}}, {"purpose": "redirect"})
    assert not matches({"purpose": {"any_of": ["refuse"]}}, {"purpose": "greet"})


def test_matching_a_list_needs_every_expected_item_present() -> None:
    assert matches({"unknown": ["a"]}, {"unknown": ["b", "a"]})
    assert not matches({"unknown": ["a", "c"]}, {"unknown": ["a"]})
