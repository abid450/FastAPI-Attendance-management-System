"""Allow attendance rows to represent employees who did not check in."""
from alembic import op
import sqlalchemy as sa

revision = "0003_attendance_absence_records"
down_revision = "0002_optional_user_phone"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "attendances", "check_in_at",
        existing_type=sa.DateTime(timezone=True), nullable=True,
    )


def downgrade() -> None:
    op.execute("DELETE FROM attendances WHERE check_in_at IS NULL")
    op.alter_column(
        "attendances", "check_in_at",
        existing_type=sa.DateTime(timezone=True), nullable=False,
    )
