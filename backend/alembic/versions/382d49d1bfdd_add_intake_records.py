"""add_intake_records

Revision ID: 382d49d1bfdd
Revises: 80f51ea1fece
Create Date: 2026-06-08 15:01:17.371248

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '382d49d1bfdd'
down_revision: Union[str, Sequence[str], None] = '80f51ea1fece'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('intake_records',
    sa.Column('id', sa.String(36), nullable=False),
    sa.Column('task_id', sa.String(36), nullable=False),
    sa.Column('source_channel', sa.String(length=50), nullable=False),
    sa.Column('source_id', sa.String(length=255), nullable=True),
    sa.Column('extracted_text', sa.Text(), nullable=True),
    sa.Column('metadata_json', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('task_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('intake_records')
