import pytest

from sahayak.core.config import Settings


@pytest.mark.parametrize(
    "raw",
    ['"postgresql://u:p@host/db"', "'postgresql://u:p@host/db'", '  "postgresql://u:p@host/db"  '],
)
def test_quotes_around_a_pasted_database_url_are_removed(raw: str) -> None:
    settings = Settings(_env_file=None, database_url=raw)

    assert settings.database_url == "postgresql+asyncpg://u:p@host/db"


def test_a_long_secret_in_quotes_counts_as_set_in_production() -> None:
    secret = "s" * 40

    settings = Settings(_env_file=None, environment="production", jwt_secret=f'"{secret}"')

    assert settings.jwt_secret == secret


def test_a_value_without_quotes_is_left_alone() -> None:
    settings = Settings(_env_file=None, mail_from="Sahayak <hello@example.com>")

    assert settings.mail_from == "Sahayak <hello@example.com>"
