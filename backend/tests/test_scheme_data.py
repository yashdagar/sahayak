from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from sqlalchemy import func, select

from sahayak.core.db import Database
from sahayak.eligibility.schemes import SCHEMES
from sahayak.forms.catalog.schema import load_catalog
from sahayak.schemes.models import (
    CatalogField,
    FormDefinitionRow,
    Scheme,
    SchemeDocument,
    SchemeRule,
)
from sahayak.schemes.sync import load_schemes, sync_reference_data
from tests.test_seed import migrated, settings_for

IN_SCOPE = {"up_ration_card", "up_income_certificate", "up_old_age_pension", "up_widow_pension"}


@pytest.fixture
async def synced(tmp_path: Path) -> AsyncIterator[Database]:
    db = await migrated(settings_for(tmp_path))
    await sync_reference_data(db)
    try:
        yield db
    finally:
        await db.dispose()


async def rules_of(db: Database, scheme_id: str) -> list[SchemeRule]:
    async with db.sessions() as session:
        rows = await session.scalars(
            select(SchemeRule)
            .where(SchemeRule.scheme_id == scheme_id)
            .order_by(SchemeRule.position)
        )
        return list(rows)


async def document_keys(db: Database, scheme_id: str) -> list[str]:
    async with db.sessions() as session:
        rows = await session.scalars(
            select(SchemeDocument.document_key)
            .where(SchemeDocument.scheme_id == scheme_id)
            .order_by(SchemeDocument.position)
        )
        return list(rows)


async def test_the_four_schemes_in_scope_are_in_the_database(synced: Database) -> None:
    async with synced.sessions() as session:
        ids = set(await session.scalars(select(Scheme.id)))

    assert ids == IN_SCOPE


async def test_pension_rules_are_the_eligibility_engine_rules(synced: Database) -> None:
    rules = await rules_of(synced, "up_old_age_pension")

    assert [(r.field_key, r.op, r.value, r.only_if_area) for r in rules] == [
        ("age", "gte", 60, None),
        ("annual_income", "lte", 46_080, "rural"),
        ("annual_income", "lte", 56_460, "urban"),
        ("other_pension", "is_false", None, None),
    ]
    assert rules[0].reason_hi == "उम्र कम से कम 60 साल होनी चाहिए"


async def test_the_ration_card_rules_are_its_exclusions_and_inclusions(synced: Database) -> None:
    rules = await rules_of(synced, "up_ration_card")

    effects = {r.op for r in rules}
    assert len(rules) == 21
    assert effects == {"exclude_if_true", "exclude_if_above", "include_if_true"}


async def test_the_income_certificate_has_no_eligibility_rule(synced: Database) -> None:
    assert await rules_of(synced, "up_income_certificate") == []


async def test_documents_are_listed_in_the_order_they_are_asked(synced: Database) -> None:
    assert await document_keys(synced, "up_widow_pension") == [
        "aadhaar_copy",
        "bank_passbook_first_page",
        "income_certificate",
        "husband_death_certificate",
        "applicant_photo",
        "no_other_pension_affidavit",
    ]


async def test_pensions_need_an_income_certificate_first(synced: Database) -> None:
    async with synced.sessions() as session:
        pension = await session.get(Scheme, "up_old_age_pension")

    assert pension is not None
    assert pension.requires == ["up_income_certificate"]
    assert pension.exclusive_group == "up_state_pension"


async def test_every_form_version_and_catalog_field_is_stored(synced: Database) -> None:
    async with synced.sessions() as session:
        forms = {f.id: f.verified for f in await session.scalars(select(FormDefinitionRow))}
        fields = await session.scalar(select(func.count()).select_from(CatalogField))

    assert forms == {
        "up_ration_card_rural": True,
        "up_income_certificate": False,
        "up_old_age_pension": False,
        "up_widow_pension": False,
    }
    assert fields == len(load_catalog().fields)


async def test_loading_twice_changes_nothing(synced: Database) -> None:
    async def counts() -> list[int | None]:
        async with synced.sessions() as session:
            return [
                await session.scalar(select(func.count()).select_from(table))
                for table in (Scheme, SchemeRule, SchemeDocument, CatalogField, FormDefinitionRow)
            ]

    before = await counts()
    await sync_reference_data(synced)

    assert await counts() == before


def test_pension_names_and_sources_match_the_eligibility_engine() -> None:
    engine = {s.id: s for s in SCHEMES}
    for entry in load_schemes():
        if entry.rules_from == "engine":
            assert entry.name_en == engine[entry.id].name_en
            assert entry.name_hi == engine[entry.id].name_hi
            assert entry.source_url == engine[entry.id].source_url
            assert entry.exclusive_group == engine[entry.id].exclusive_group


def test_every_scheme_points_at_a_real_form_and_real_prerequisites() -> None:
    entries = load_schemes()
    forms = load_catalog().forms
    ids = {e.id for e in entries}
    for entry in entries:
        assert entry.form_id in forms
        assert forms[entry.form_id or ""].scheme_id == entry.id
        assert set(entry.requires) <= ids
