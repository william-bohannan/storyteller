"""debug context columns

Revision ID: 0003
Revises: 0002
Create Date: 2026-08-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "stories",
        sa.Column(
            "last_ai_context",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.add_column("scenes", sa.Column("summary", sa.Text(), nullable=True))
    op.add_column("scenes", sa.Column("goal", sa.Text(), nullable=True))
    op.add_column("scenes", sa.Column("conflict", sa.Text(), nullable=True))
    op.add_column("scenes", sa.Column("outcome", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("scenes", "outcome")
    op.drop_column("scenes", "conflict")
    op.drop_column("scenes", "goal")
    op.drop_column("scenes", "summary")
    op.drop_column("stories", "last_ai_context")
