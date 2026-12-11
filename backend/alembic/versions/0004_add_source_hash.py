"""track the content hash of imported PDFs

Revision ID: 0004_add_source_hash
Revises: 0003_strengthen_relationships
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_add_source_hash"
down_revision = "0003_strengthen_relationships"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("questions", sa.Column("source_hash", sa.String(length=64), nullable=True))
    op.create_index("ix_questions_source_hash", "questions", ["source_hash"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_questions_source_hash", table_name="questions")
    op.drop_column("questions", "source_hash")
