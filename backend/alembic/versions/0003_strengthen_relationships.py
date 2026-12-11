"""add foreign keys and cascade relationships

Revision ID: 0003_strengthen_relationships
Revises: 0002_add_submission_id
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_strengthen_relationships"
down_revision = "0002_add_submission_id"
branch_labels = None
depends_on = None


def _table_exists(bind, name: str) -> bool:
    return sa.inspect(bind).has_table(name)


def _table_spec(name: str, with_cascade: bool) -> sa.Table:
    metadata = sa.MetaData()
    cascade = "CASCADE" if with_cascade else None
    if name in {"options", "bookmarks", "question_stats"}:
        sa.Table("questions", metadata, sa.Column("id", sa.Integer, primary_key=True))
    if name == "quiz_attempt_payloads":
        sa.Table("quiz_attempts", metadata, sa.Column("id", sa.Integer, primary_key=True))

    if name == "options":
        return sa.Table(
            name,
            metadata,
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "question_id",
                sa.Integer,
                *([sa.ForeignKey("questions.id", ondelete=cascade)] if with_cascade else []),
                nullable=False,
            ),
            sa.Column("option_label", sa.String, nullable=False),
            sa.Column("option_text", sa.Text, nullable=False),
            sa.Column("display_order", sa.Integer),
        )

    if name == "bookmarks":
        return sa.Table(
            name,
            metadata,
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "question_id",
                sa.Integer,
                *([sa.ForeignKey("questions.id", ondelete=cascade)] if with_cascade else []),
                unique=True,
                nullable=False,
            ),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    if name == "question_stats":
        return sa.Table(
            name,
            metadata,
            sa.Column(
                "question_id",
                sa.Integer,
                *([sa.ForeignKey("questions.id", ondelete=cascade)] if with_cascade else []),
                primary_key=True,
            ),
            sa.Column("times_seen", sa.Integer, server_default="0"),
            sa.Column("times_correct", sa.Integer, server_default="0"),
            sa.Column("times_incorrect", sa.Integer, server_default="0"),
        )

    if name == "quiz_attempt_payloads":
        return sa.Table(
            name,
            metadata,
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "attempt_id",
                sa.Integer,
                *([sa.ForeignKey("quiz_attempts.id", ondelete=cascade)] if with_cascade else []),
                nullable=False,
            ),
            sa.Column("payload", sa.Text),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    raise ValueError(f"Unsupported relationship table: {name}")


def _remove_orphans() -> None:
    op.execute(sa.text("DELETE FROM options WHERE question_id NOT IN (SELECT id FROM questions)"))
    op.execute(sa.text("DELETE FROM bookmarks WHERE question_id NOT IN (SELECT id FROM questions)"))
    op.execute(sa.text("DELETE FROM question_stats WHERE question_id NOT IN (SELECT id FROM questions)"))
    if _table_exists(op.get_bind(), "quiz_attempt_payloads"):
        op.execute(sa.text("DELETE FROM quiz_attempt_payloads WHERE attempt_id NOT IN (SELECT id FROM quiz_attempts)"))


def _rebuild(name: str, with_cascade: bool) -> None:
    with op.batch_alter_table(
        name,
        recreate="always",
        copy_from=_table_spec(name, with_cascade),
    ):
        pass


def upgrade() -> None:
    bind = op.get_bind()
    _remove_orphans()

    for table_name in ("options", "bookmarks", "question_stats"):
        _rebuild(table_name, with_cascade=True)

    if _table_exists(bind, "quiz_attempt_payloads"):
        _rebuild("quiz_attempt_payloads", with_cascade=True)
    else:
        op.create_table(
            "quiz_attempt_payloads",
            sa.Column("id", sa.Integer, primary_key=True),
            sa.Column(
                "attempt_id",
                sa.Integer,
                sa.ForeignKey("quiz_attempts.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("payload", sa.Text),
            sa.Column("created_at", sa.DateTime, server_default=sa.text("CURRENT_TIMESTAMP")),
        )


def downgrade() -> None:
    for table_name in ("options", "bookmarks", "question_stats"):
        _rebuild(table_name, with_cascade=False)

    if _table_exists(op.get_bind(), "quiz_attempt_payloads"):
        _rebuild("quiz_attempt_payloads", with_cascade=False)
