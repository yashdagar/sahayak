"""people an account acts for

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-29 12:00:00.000000
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    people = op.create_table(
        "people",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("display_name_hi", sa.String(length=80), nullable=True),
        sa.Column("display_name_en", sa.String(length=80), nullable=True),
        sa.Column("relation", sa.String(length=16), nullable=False),
        sa.Column("is_self", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["account_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_people_account_id"), "people", ["account_id"], unique=False)
    with op.batch_alter_table("conversations") as batch:
        batch.add_column(sa.Column("subject_person_id", sa.String(length=36), nullable=True))
        batch.create_foreign_key(
            "fk_conversations_subject_person",
            "people",
            ["subject_person_id"],
            ["id"],
            ondelete="SET NULL",
        )
    users = op.get_bind().execute(sa.text("SELECT id, name FROM users")).all()
    now = datetime.now(UTC)
    op.bulk_insert(
        people,
        [
            {
                "id": str(uuid.uuid4()),
                "account_id": user_id,
                "display_name_hi": None,
                "display_name_en": name,
                "relation": "self",
                "is_self": True,
                "created_at": now,
                "last_used_at": None,
                "archived_at": None,
            }
            for user_id, name in users
        ],
    )


def downgrade() -> None:
    with op.batch_alter_table("conversations") as batch:
        batch.drop_constraint("fk_conversations_subject_person", type_="foreignkey")
        batch.drop_column("subject_person_id")
    op.drop_index(op.f("ix_people_account_id"), table_name="people")
    op.drop_table("people")
