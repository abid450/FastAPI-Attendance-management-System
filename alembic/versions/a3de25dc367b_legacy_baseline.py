"""Compatibility marker for the schema revision already stored in existing DBs.

Revision ID: a3de25dc367b
Revises:

This historical revision's schema is already present in deployed databases.
New installations receive the complete current metadata from the next revision.
"""
from typing import Sequence

revision: str = "a3de25dc367b"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    # This bridge only restores Alembic's history graph; it changes no schema.
    pass
