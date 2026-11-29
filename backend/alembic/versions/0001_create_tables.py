"""create initial tables

Revision ID: 0001_create_tables
Revises: 
Create Date: 2026-06-16
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_create_tables'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'questions',
        sa.Column('id', sa.Integer, primary_key=True, index=True),
        sa.Column('topic_code', sa.String, nullable=False),
        sa.Column('topic_name', sa.String, nullable=False),
        sa.Column('question_text', sa.Text, nullable=False),
        sa.Column('correct_option', sa.String, nullable=False),
        sa.Column('explanation', sa.Text),
        sa.Column('source_pdf', sa.String),
        sa.Column('pdf_page', sa.Integer),
        sa.Column('parse_status', sa.String, server_default='pending'),
        sa.Column('seen', sa.Integer, server_default='0'),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'options',
        sa.Column('id', sa.Integer, primary_key=True, index=True),
        sa.Column('question_id', sa.Integer, sa.ForeignKey('questions.id'), nullable=False),
        sa.Column('option_label', sa.String, nullable=False),
        sa.Column('option_text', sa.Text, nullable=False),
        sa.Column('display_order', sa.Integer),
    )

    op.create_table(
        'bookmarks',
        sa.Column('id', sa.Integer, primary_key=True, index=True),
        sa.Column('question_id', sa.Integer, unique=True, nullable=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'quiz_attempts',
        sa.Column('id', sa.Integer, primary_key=True, index=True),
        sa.Column('score', sa.Integer),
        sa.Column('total_questions', sa.Integer),
        sa.Column('percentage', sa.Float),
        sa.Column('duration_seconds', sa.Integer),
        sa.Column('created_at', sa.DateTime, server_default=sa.text('CURRENT_TIMESTAMP')),
    )

    op.create_table(
        'question_stats',
        sa.Column('question_id', sa.Integer, primary_key=True),
        sa.Column('times_seen', sa.Integer, server_default='0'),
        sa.Column('times_correct', sa.Integer, server_default='0'),
        sa.Column('times_incorrect', sa.Integer, server_default='0'),
    )


def downgrade():
    op.drop_table('question_stats')
    op.drop_table('quiz_attempts')
    op.drop_table('bookmarks')
    op.drop_table('options')
    op.drop_table('questions')
