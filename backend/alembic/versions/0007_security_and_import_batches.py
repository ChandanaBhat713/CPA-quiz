"""add account security and import batch tracking

Revision ID: 0007_security_and_import_batches
Revises: 0006_scope_learning_data
"""

from alembic import op
import sqlalchemy as sa


revision = "0007_security_and_import_batches"
down_revision = "0006_scope_learning_data"
branch_labels = None
depends_on = None


def _has_table(bind, name: str) -> bool:
    return sa.inspect(bind).has_table(name)


def _columns(bind, table_name: str) -> set[str]:
    return {column["name"] for column in sa.inspect(bind).get_columns(table_name)}


def upgrade() -> None:
    bind = op.get_bind()

    user_columns = _columns(bind, "users")
    if "email" not in user_columns:
        op.add_column("users", sa.Column("email", sa.String(length=255), nullable=True))
        op.create_index("ix_users_email", "users", ["email"], unique=True)
    if "email_verified" not in user_columns:
        op.add_column("users", sa.Column("email_verified", sa.Boolean, nullable=False, server_default="0"))

    if not _has_table(bind, "password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("user_id", sa.Integer, nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime, nullable=False),
            sa.Column("used_at", sa.DateTime),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("ix_password_reset_tokens_id", "password_reset_tokens", ["id"], unique=False)
        op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"], unique=False)
        op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True)

    if not _has_table(bind, "email_verification_tokens"):
        op.create_table(
            "email_verification_tokens",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("user_id", sa.Integer, nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime, nullable=False),
            sa.Column("used_at", sa.DateTime),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("ix_email_verification_tokens_id", "email_verification_tokens", ["id"], unique=False)
        op.create_index("ix_email_verification_tokens_user_id", "email_verification_tokens", ["user_id"], unique=False)
        op.create_index("ix_email_verification_tokens_token_hash", "email_verification_tokens", ["token_hash"], unique=True)

    if not _has_table(bind, "import_batches"):
        op.create_table(
            "import_batches",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("source_hash", sa.String(length=64), nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("topic_code", sa.String(length=32), nullable=False),
            sa.Column("topic_name", sa.String(length=255), nullable=False),
            sa.Column("uploaded_by", sa.Integer, nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="processing"),
            sa.Column("total_questions", sa.Integer, nullable=False, server_default="0"),
            sa.Column("approved_questions", sa.Integer, nullable=False, server_default="0"),
            sa.Column("invalid_questions", sa.Integer, nullable=False, server_default="0"),
            sa.Column("error_message", sa.Text),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="SET NULL"),
        )
        op.create_index("ix_import_batches_id", "import_batches", ["id"], unique=False)
        op.create_index("ix_import_batches_source_hash", "import_batches", ["source_hash"], unique=True)
        op.create_index("ix_import_batches_uploaded_by", "import_batches", ["uploaded_by"], unique=False)

    question_columns = _columns(bind, "questions")
    if "import_batch_id" not in question_columns:
        with op.batch_alter_table("questions") as batch:
            batch.add_column(sa.Column("import_batch_id", sa.Integer, nullable=True))
            batch.create_foreign_key(
                "fk_questions_import_batch_id",
                "import_batches",
                ["import_batch_id"],
                ["id"],
                ondelete="SET NULL",
            )
        op.create_index("ix_questions_import_batch_id", "questions", ["import_batch_id"], unique=False)
    if "parse_error" not in question_columns:
        op.add_column("questions", sa.Column("parse_error", sa.Text, nullable=True))


def downgrade() -> None:
    raise RuntimeError("Downgrading account security and import batches is not supported.")
