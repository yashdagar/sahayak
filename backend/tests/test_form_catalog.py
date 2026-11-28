import pytest
from pydantic import ValidationError

from sahayak.forms.catalog.schema import (
    Catalog,
    FieldDef,
    FormDefinition,
    Storage,
    Subject,
    load_catalog,
)


def test_the_catalog_loads_and_every_form_uses_known_fields() -> None:
    catalog = load_catalog()

    assert "up_ration_card_rural" in catalog.forms
    for form in catalog.forms.values():
        assert set(form.field_keys()) <= set(catalog.fields)


def test_aadhaar_is_marked_never_stored() -> None:
    fields = load_catalog().fields

    assert fields["aadhaar_number"].storage == Storage.never_stored
    assert fields["aadhaar_enrolment_id"].storage == Storage.never_stored


def test_bank_account_and_mobile_are_encrypted_at_rest() -> None:
    fields = load_catalog().fields

    assert fields["bank_account_number"].storage == Storage.encrypted
    assert fields["mobile"].storage == Storage.encrypted


def test_every_form_records_where_it_was_read_from() -> None:
    for form in load_catalog().forms.values():
        assert form.source.url.startswith("https://")
        assert form.source.read_on


def test_the_ration_card_is_a_household_form_with_the_head_rule() -> None:
    form = load_catalog().forms["up_ration_card_rural"]

    assert form.applies_to == "household"
    assert form.head_rule_en and "eldest woman" in form.head_rule_en
    assert form.repeating[0].subject == Subject.member


def test_the_ration_card_lists_its_exclusion_and_inclusion_questions() -> None:
    effects = {c.key: c.effect for c in load_catalog().forms["up_ration_card_rural"].eligibility}

    assert effects["owns_four_wheeler"] == "exclude_if_true"
    assert effects["landless_labourer_family"] == "include_if_true"
    assert len(effects) == 21


def test_choice_fields_need_choices() -> None:
    with pytest.raises(ValidationError):
        FieldDef(key="x", label_hi="x", label_en="x", type="choice", owner="person")


def test_a_form_that_uses_an_unknown_field_is_rejected() -> None:
    catalog = load_catalog()
    form = catalog.forms["up_ration_card_rural"].model_copy(deep=True)
    form.sections[0].fields[0].key = "does_not_exist"

    with pytest.raises(ValidationError, match="unknown fields"):
        Catalog(fields=catalog.fields, forms={form.id: FormDefinition.model_validate(form)})


def test_field_keys_are_snake_case() -> None:
    with pytest.raises(ValidationError):
        FieldDef(key="Bad Key", label_hi="x", label_en="x", type="text", owner="person")
