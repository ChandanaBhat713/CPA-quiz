"""scope learning data to users

Revision ID: 0006_scope_learning_data
Revises: 0005_add_users_and_sessions
"""

from alembic import op
import sqlalchemy as sa


revision = "0006_scope_learning_data"
down_revision = "0005_add_users_and_sessions"
branch_labels = None
depends_on = None


def _columns(bind, table_name: str) -> set[str]:
    return {column["name"] for column in sa.inspect(bind).get_columns(table_name)}


def _rebuild_quiz_attempts() -> None:
    metadata = sa.MetaData()
    sa.Table("users", metadata, sa.Column("id", sa.Integer, primary_key=True))
    op.create_table(
        "_new_quiz_attempts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("score", sa.Integer),
        sa.Column("total_questions", sa.Integer),
        sa.Column("percentage", sa.Float),
        sa.Column("duration_seconds", sa.Integer),
        sa.Column("submission_id", sa.String),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.execute(
        sa.text(
            "INSERT INTO _new_quiz_attempts "
            "(id, score, total_questions, percentage, duration_seconds, submission_id, created_at) "
            "SELECT id, score, total_questions, percentage, duration_seconds, submission_id, created_at "
            "FROM quiz_attempts"
        )
    )
    op.drop_table("quiz_attempts")
    op.rename_table("_new_quiz_attempts", "quiz_attempts")
    op.create_index("ix_quiz_attempts_id", "quiz_attempts", ["id"], unique=False)
    op.create_index("ix_quiz_attempts_submission_id", "quiz_attempts", ["submission_id"], unique=True)
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"], unique=False)


def _rebuild_bookmarks() -> None:
    metadata = sa.MetaData()
    sa.Table("questions", metadata, sa.Column("id", sa.Integer, primary_key=True))
    sa.Table("users", metadata, sa.Column("id", sa.Integer, primary_key=True))
    op.create_table(
        "_new_bookmarks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("user_id", "question_id", name="uq_bookmarks_user_question"),
    )
    op.execute(
        sa.text(
            "INSERT INTO _new_bookmarks (id, question_id, created_at) "
            "SELECT id, question_id, created_at FROM bookmarks"
        )
    )
    op.drop_table("bookmarks")
    op.rename_table("_new_bookmarks", "bookmarks")
    op.create_index("ix_bookmarks_id", "bookmarks", ["id"], unique=False)
    op.create_index("ix_bookmarks_user_id", "bookmarks", ["user_id"], unique=False)


def _rebuild_question_stats() -> None:
    metadata = sa.MetaData()
    sa.Table("questions", metadata, sa.Column("id", sa.Integer, primary_key=True))
    sa.Table("users", metadata, sa.Column("id", sa.Integer, primary_key=True))
    op.create_table(
        "_new_question_stats",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("question_id", sa.Integer, sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("times_seen", sa.Integer, server_default="0"),
        sa.Column("times_correct", sa.Integer, server_default="0"),
        sa.Column("times_incorrect", sa.Integer, server_default="0"),
        sa.UniqueConstraint("user_id", "question_id", name="uq_question_stats_user_question"),
    )
    op.execute(
        sa.text(
            "INSERT INTO _new_question_stats "
            "(question_id, times_seen, times_correct, times_incorrect) "
            "SELECT question_id, times_seen, times_correct, times_incorrect FROM question_stats"
        )
    )
    op.drop_table("question_stats")
    op.rename_table("_new_question_stats", "question_stats")
    op.create_index("ix_question_stats_id", "question_stats", ["id"], unique=False)
    op.create_index("ix_question_stats_question_id", "question_stats", ["question_id"], unique=False)
    op.create_index("ix_question_stats_user_id", "question_stats", ["user_id"], unique=False)


def upgrade() -> None:
    bind = op.get_bind()
    op.execute(sa.text("DROP TABLE IF EXISTS _alembic_tmp_quiz_attempts"))
    op.execute(sa.text("DROP TABLE IF EXISTS _new_quiz_attempts"))

    if "user_id" not in _columns(bind, "quiz_attempts"):
        _rebuild_quiz_attempts()

    if "user_id" not in _columns(bind, "bookmarks"):
        op.execute(sa.text("DROP INDEX IF EXISTS ix_bookmarks_user_id"))
        _rebuild_bookmarks()

    stat_columns = _columns(bind, "question_stats")
    if "id" not in stat_columns or "user_id" not in stat_columns:
        _rebuild_question_stats()


def downgrade() -> None:
    raise RuntimeError("Downgrading user-scoped learning data is not supported.")
