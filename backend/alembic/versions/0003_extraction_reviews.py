"""Append-only, source-linked extraction reviews."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "extraction_reviews",
        sa.Column("id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "run_id", sa.Integer(), sa.ForeignKey("extraction_runs.id"), nullable=False
        ),
        sa.Column(
            "reviewer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("result", JSONB(), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft', 'validated', 'rejected')", name="status"
        ),
    )
    op.create_index("ix_extraction_reviews_run_id", "extraction_reviews", ["run_id"])
    op.create_index(
        "ix_extraction_reviews_reviewer_id", "extraction_reviews", ["reviewer_id"]
    )


def downgrade() -> None:
    op.drop_table("extraction_reviews")
