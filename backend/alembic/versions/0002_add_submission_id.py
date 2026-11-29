"""add idempotency key to quiz attempts

Revision ID: 0002_add_submission_id
Revises: 0001_create_tables
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_add_submission_id"
down_revision = "0001_create_tables"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("quiz_attempts", sa.Column("submission_id", sa.String(), nullable=True))
    op.create_index(
        "ix_quiz_attempts_submission_id",
        "quiz_attempts",
        ["submission_id"],
        unique=True,
    )


def downgrade():
    op.drop_index("ix_quiz_attempts_submission_id", table_name="quiz_attempts")
    op.drop_column("quiz_attempts", "submission_id")
