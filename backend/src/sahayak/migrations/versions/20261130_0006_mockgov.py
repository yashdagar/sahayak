"""registrations held by the mock government portals

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-30 06:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mockgov_registrations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("site", sa.String(length=32), nullable=False),
        sa.Column("scheme", sa.String(length=64), nullable=False),
        sa.Column("registration_no", sa.String(length=40), nullable=False),
        sa.Column("mobile", sa.String(length=15), nullable=True),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_mockgov_registrations_site"), "mockgov_registrations", ["site"], unique=False
    )
    op.create_index(
        op.f("ix_mockgov_registrations_registration_no"),
        "mockgov_registrations",
        ["registration_no"],
        unique=True,
    )
    op.create_index(
        op.f("ix_mockgov_registrations_mobile"), "mockgov_registrations", ["mobile"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_mockgov_registrations_mobile"), table_name="mockgov_registrations")
    op.drop_index(
        op.f("ix_mockgov_registrations_registration_no"), table_name="mockgov_registrations"
    )
    op.drop_index(op.f("ix_mockgov_registrations_site"), table_name="mockgov_registrations")
    op.drop_table("mockgov_registrations")
