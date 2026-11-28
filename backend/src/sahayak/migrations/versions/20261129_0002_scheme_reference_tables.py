"""scheme reference tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-29 02:02:48.731080
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "field_catalog",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("label_en", sa.String(length=200), nullable=False),
        sa.Column("label_hi", sa.String(length=200), nullable=False),
        sa.Column("type", sa.String(length=16), nullable=False),
        sa.Column("owner", sa.String(length=16), nullable=False),
        sa.Column("storage", sa.String(length=16), nullable=False),
        sa.Column("choices", sa.JSON(), nullable=False),
        sa.Column("proof_en", sa.String(length=200), nullable=True),
        sa.Column("proof_hi", sa.String(length=200), nullable=True),
        sa.PrimaryKeyConstraint("key"),
    )
    op.create_table(
        "schemes",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=False),
        sa.Column("name_hi", sa.String(length=200), nullable=False),
        sa.Column("shape", sa.String(length=16), nullable=False),
        sa.Column("state", sa.String(length=8), nullable=False),
        sa.Column("department_en", sa.String(length=200), nullable=False),
        sa.Column("department_hi", sa.String(length=200), nullable=False),
        sa.Column("issued_by_en", sa.String(length=200), nullable=False),
        sa.Column("issued_by_hi", sa.String(length=200), nullable=False),
        sa.Column("applicant_en", sa.String(length=200), nullable=False),
        sa.Column("applicant_hi", sa.String(length=200), nullable=False),
        sa.Column("benefit_en", sa.Text(), nullable=False),
        sa.Column("benefit_hi", sa.Text(), nullable=False),
        sa.Column("fee_rupees", sa.Integer(), nullable=True),
        sa.Column("portal_url", sa.String(length=300), nullable=False),
        sa.Column("source_url", sa.String(length=300), nullable=False),
        sa.Column("exclusive_group", sa.String(length=64), nullable=True),
        sa.Column("requires", sa.JSON(), nullable=False),
        sa.Column("form_id", sa.String(length=64), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "form_definitions",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("scheme_id", sa.String(length=64), nullable=False),
        sa.Column("state", sa.String(length=8), nullable=True),
        sa.Column("title_en", sa.Text(), nullable=False),
        sa.Column("title_hi", sa.Text(), nullable=False),
        sa.Column("portal_url", sa.String(length=300), nullable=False),
        sa.Column("applies_to", sa.String(length=16), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False),
        sa.Column("source_url", sa.String(length=300), nullable=False),
        sa.Column("definition", sa.JSON(), nullable=False),
        sa.Column("loaded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["scheme_id"],
            ["schemes.id"],
        ),
        sa.PrimaryKeyConstraint("id", "version"),
    )
    with op.batch_alter_table("form_definitions", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_form_definitions_scheme_id"), ["scheme_id"], unique=False
        )

    op.create_table(
        "scheme_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scheme_id", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("document_key", sa.String(length=64), nullable=False),
        sa.Column("label_en", sa.String(length=200), nullable=False),
        sa.Column("label_hi", sa.String(length=200), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("when_en", sa.String(length=200), nullable=True),
        sa.Column("when_hi", sa.String(length=200), nullable=True),
        sa.Column("made_by_sahayak", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scheme_id", "document_key"),
    )
    with op.batch_alter_table("scheme_documents", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_scheme_documents_scheme_id"), ["scheme_id"], unique=False
        )

    op.create_table(
        "scheme_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scheme_id", sa.String(length=64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("field_key", sa.String(length=64), nullable=False),
        sa.Column("op", sa.String(length=32), nullable=False),
        sa.Column("value", sa.JSON(), nullable=True),
        sa.Column("only_if_area", sa.String(length=16), nullable=True),
        sa.Column("reason_en", sa.Text(), nullable=True),
        sa.Column("reason_hi", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scheme_id", "position"),
    )
    with op.batch_alter_table("scheme_rules", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_scheme_rules_scheme_id"), ["scheme_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("scheme_rules", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_scheme_rules_scheme_id"))

    op.drop_table("scheme_rules")
    with op.batch_alter_table("scheme_documents", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_scheme_documents_scheme_id"))

    op.drop_table("scheme_documents")
    with op.batch_alter_table("form_definitions", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_form_definitions_scheme_id"))

    op.drop_table("form_definitions")
    op.drop_table("schemes")
    op.drop_table("field_catalog")
