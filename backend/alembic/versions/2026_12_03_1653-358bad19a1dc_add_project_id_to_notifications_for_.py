"""add project_id to notifications for project links

Why: a "You were added to project X" notification is about a project, not a
task, so it needs its own link ("Open project") in the app.

Revision ID: 358bad19a1dc
Revises: d10c74c72e16
Create Date: 2026-12-03 16:53:43.572401

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '358bad19a1dc'
down_revision: Union[str, None] = 'd10c74c72e16'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# A fixed name, so downgrade() can find and drop the same constraint
FK_NAME = "fk_notifications_project_id_projects"


def upgrade() -> None:
    """Apply this migration (move the database forward)."""
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.add_column(sa.Column('project_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_notifications_project_id'), ['project_id'], unique=False)
        batch_op.create_foreign_key(FK_NAME, 'projects', ['project_id'], ['id'], ondelete='SET NULL')

    # Fill the new column for EXISTING task notifications: take the project
    # of the task they point to. (Plain SQL - works on SQLite and PostgreSQL.)
    op.execute(
        "UPDATE notifications SET project_id = "
        "(SELECT tasks.project_id FROM tasks WHERE tasks.id = notifications.task_id) "
        "WHERE task_id IS NOT NULL"
    )


def downgrade() -> None:
    """Undo this migration (move the database back)."""
    with op.batch_alter_table('notifications', schema=None) as batch_op:
        batch_op.drop_constraint(FK_NAME, type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_notifications_project_id'))
        batch_op.drop_column('project_id')
