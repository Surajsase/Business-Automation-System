"""add_task_assignment

Revision ID: b8c453c1213a
Revises: 694594c57ae6
Create Date: 2026-06-08 15:30:07.725830

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b8c453c1213a'
down_revision: Union[str, Sequence[str], None] = '694594c57ae6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('tasks', sa.Column('assigned_to', sa.String(36), nullable=True))
    op.create_foreign_key(
        'fk_tasks_assigned_to_employees',
        'tasks', 'employees',
        ['assigned_to'], ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_tasks_assigned_to_employees', 'tasks', type_='foreignkey')
    op.drop_column('tasks', 'assigned_to')

