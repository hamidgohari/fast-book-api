"""add user role

Revision ID: 6109fb9f7b7d
Revises: 5e732f65440e
Create Date: 2026-07-17 04:49:54.518968

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '6109fb9f7b7d'
down_revision: Union[str, Sequence[str], None] = '5e732f65440e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.add_column('user', sa.Column('role', sa.String(), nullable=False, server_default='user'))

def downgrade():
    op.drop_column('user', 'role')
