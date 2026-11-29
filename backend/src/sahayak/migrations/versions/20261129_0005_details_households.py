"""details, households and who an application is for

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-29 20:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_details",
        sa.Column("person_id", sa.String(length=36), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["person_id"], ["people.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("person_id"),
    )
    op.create_table(
        "households",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_households_account_id"), "households", ["account_id"], unique=False)
    op.create_table(
        "household_members",
        sa.Column("household_id", sa.String(length=36), nullable=False),
        sa.Column("person_id", sa.String(length=36), nullable=False),
        sa.Column("relation_to_head", sa.String(length=16), nullable=True),
        sa.Column("is_head", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["household_id"], ["households.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["person_id"], ["people.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("household_id", "person_id"),
        sa.UniqueConstraint("person_id"),
    )
    with op.batch_alter_table("applications") as batch:
        batch.add_column(sa.Column("person_id", sa.String(length=36), nullable=True))
        batch.add_column(sa.Column("household_id", sa.String(length=36), nullable=True))
        batch.create_index(op.f("ix_applications_person_id"), ["person_id"], unique=False)
        batch.create_index(op.f("ix_applications_household_id"), ["household_id"], unique=False)
        batch.create_foreign_key(
            "fk_applications_person", "people", ["person_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_foreign_key(
            "fk_applications_household", "households", ["household_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    with op.batch_alter_table("applications") as batch:
        batch.drop_constraint("fk_applications_household", type_="foreignkey")
        batch.drop_constraint("fk_applications_person", type_="foreignkey")
        batch.drop_index(op.f("ix_applications_household_id"))
        batch.drop_index(op.f("ix_applications_person_id"))
        batch.drop_column("household_id")
        batch.drop_column("person_id")
    op.drop_table("household_members")
    op.drop_index(op.f("ix_households_account_id"), table_name="households")
    op.drop_table("households")
    op.drop_table("user_details")
