"""Allow administrators to sign in without a phone number.

Revision ID: 0002_optional_user_phone
Revises: 0001_application_schema
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_optional_user_phone"
down_revision = "0001_application_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ইমেইলভিত্তিক অ্যাডমিন অ্যাকাউন্টে ফোন নম্বর ঐচ্ছিক করে।
    op.alter_column(
        "users",
        "phone",
        existing_type=sa.String(length=20),
        nullable=True,
    )


def downgrade() -> None:
    # ফোনবিহীন অ্যাকাউন্ট থাকলে downgrade ব্যর্থ হবে, তাই আগে সেগুলো ঠিক করতে হবে।
    op.alter_column(
        "users",
        "phone",
        existing_type=sa.String(length=20),
        nullable=False,
    )
