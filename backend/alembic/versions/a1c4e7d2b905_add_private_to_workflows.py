"""add private to workflows

Revision ID: a1c4e7d2b905
Revises: 5e62e52d7bdb
Create Date: 2026-12-27
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a1c4e7d2b905"
down_revision: str | None = "5e62e52d7bdb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("workflows", sa.Column("private", sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    op.drop_column("workflows", "private")
