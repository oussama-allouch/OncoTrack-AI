"""Store immutable source snapshots and review reasons for generated reports."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("generated_reports", sa.Column("provenance", JSONB()))
    op.add_column("generated_reports", sa.Column("review_reason", sa.Text()))


def downgrade() -> None:
    op.drop_column("generated_reports", "review_reason")
    op.drop_column("generated_reports", "provenance")
