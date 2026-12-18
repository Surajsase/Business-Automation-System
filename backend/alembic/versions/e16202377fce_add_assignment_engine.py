"""add_assignment_engine

Revision ID: e16202377fce
Revises: b8c453c1213a
Create Date: 2026-06-08 21:57:05.316717

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e16202377fce'
down_revision: Union[str, Sequence[str], None] = 'b8c453c1213a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Add columns to employees table
    op.add_column('employees', sa.Column('skills', sa.Text(), nullable=True))
    op.add_column('employees', sa.Column('certifications', sa.Text(), nullable=True))
    op.add_column('employees', sa.Column('experience_years', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('employees', sa.Column('availability_status', sa.String(50), nullable=False, server_default='AVAILABLE'))

    # 2. Create task_assignments table
    op.create_table('task_assignments',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('task_id', sa.String(36), nullable=False),
        sa.Column('employee_id', sa.String(36), nullable=False),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('breakdown_json', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['employee_id'], ['employees.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('task_id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('task_assignments')
    op.drop_column('employees', 'availability_status')
    op.drop_column('employees', 'experience_years')
    op.drop_column('employees', 'certifications')
    op.drop_column('employees', 'skills')

