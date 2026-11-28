"""Intake's questions come from scheme data and the engine's rules, not from a list in code."""

from dataclasses import replace

from sahayak.agents.intake import candidates, next_question, question_keys, rule_schemes
from sahayak.eligibility.schemes import Condition
from sahayak.forms.catalog.schema import load_catalog


def test_the_pension_questions_are_the_rule_keys() -> None:
    assert question_keys(candidates([])) == [
        "age",
        "gender",
        "area_type",
        "marital_status",
        "annual_income",
        "other_pension",
    ]


def test_every_question_is_a_catalog_key() -> None:
    fields = load_catalog().fields
    assert all(k in fields for k in question_keys(candidates([])))


def test_only_schemes_with_engine_rules_are_candidates() -> None:
    assert list(rule_schemes()) == ["up_old_age_pension", "up_widow_pension"]
    assert candidates(["up_ration_card"]) == []
    assert candidates(["up_income_certificate"]) == []


def test_the_ration_cards_eligibility_questions_are_never_asked_in_intake() -> None:
    ration = {c.key for c in load_catalog().forms["up_ration_card_rural"].eligibility}
    assert len(ration) == 21
    keys = question_keys(candidates(["up_ration_card", "up_old_age_pension"]))
    assert not ration & set(keys)


def test_changing_a_rule_changes_the_questions() -> None:
    scheme = rule_schemes()["up_old_age_pension"]
    extra = replace(
        scheme, conditions=(*scheme.conditions, Condition("income_tax_payer", "is_false"))
    )
    assert question_keys([extra])[-1] == "income_tax_payer"


def test_a_question_that_cannot_change_any_result_is_skipped() -> None:
    assert next_question([], {"gender": "male", "age": 30}) is None
    assert next_question([], {"gender": "male", "age": 66}) == "area_type"


def test_a_key_said_to_be_unknown_is_not_asked_again() -> None:
    assert next_question([], {}, skip=["age"]) == "gender"
