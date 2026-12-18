"""add_ai_extractions

Revision ID: 694594c57ae6
Revises: 382d49d1bfdd
Create Date: 2026-06-08 15:15:31.931781

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '694594c57ae6'
down_revision: Union[str, Sequence[str], None] = '382d49d1bfdd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('ai_extractions',
    sa.Column('id', sa.String(36), nullable=False),
    sa.Column('task_id', sa.String(36), nullable=False),
    sa.Column('extracted_title', sa.String(length=255), nullable=True),
    sa.Column('extracted_description', sa.Text(), nullable=True),
    sa.Column('department', sa.String(length=50), nullable=True),
    sa.Column('required_skills', sa.Text(), nullable=True),
    sa.Column('priority', sa.String(length=50), nullable=True),
    sa.Column('estimated_effort', sa.String(length=100), nullable=True),
    sa.Column('deadline', sa.DateTime(timezone=True), nullable=True),
    sa.Column('stakeholders', sa.Text(), nullable=True),
    sa.Column('confidence_score', sa.Float(), nullable=True),
    sa.Column('raw_response', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('task_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('ai_extractions')
