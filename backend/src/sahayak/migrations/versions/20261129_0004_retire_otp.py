"""retire the otp statuses

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-29 18:00:00.000000
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE applications SET status = 'review' WHERE status IN ('otp_sent', 'locked')")


def downgrade() -> None:
    pass
