"""add users and authentication sessions

Revision ID: 0005_add_users_and_sessions
Revises: 0004_add_source_hash
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_add_users_and_sessions"
down_revision = "0004_add_source_hash"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("username", sa.String(length=64), nullable=False),
            sa.Column("password_hash", sa.Text, nullable=False),
            sa.Column("role", sa.String(length=20), nullable=False, server_default="student"),
            sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        )
    existing_user_indexes = {item["name"] for item in inspector.get_indexes("users")}
    if "ix_users_id" not in existing_user_indexes:
        op.create_index("ix_users_id", "users", ["id"], unique=False)
    if "ix_users_username" not in existing_user_indexes:
        op.create_index("ix_users_username", "users", ["username"], unique=True)

    if not inspector.has_table("auth_sessions"):
        op.create_table(
            "auth_sessions",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column("user_id", sa.Integer, nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime, nullable=False),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
    existing_session_indexes = {item["name"] for item in inspector.get_indexes("auth_sessions")}
    if "ix_auth_sessions_id" not in existing_session_indexes:
        op.create_index("ix_auth_sessions_id", "auth_sessions", ["id"], unique=False)
    if "ix_auth_sessions_token_hash" not in existing_session_indexes:
        op.create_index("ix_auth_sessions_token_hash", "auth_sessions", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_auth_sessions_token_hash", table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_index("ix_users_id", table_name="users")
    op.drop_table("users")
