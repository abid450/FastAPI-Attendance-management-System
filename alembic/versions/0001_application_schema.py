"""Adopt the existing model schema and add versioned RBAC/attendance setup.

Revision ID: 0001_application_schema
Revises:
"""
from alembic import op
import sqlalchemy as sa

from database import Base
import app.models  # noqa: F401 - register all model metadata before create_all

revision = "0001_application_schema"
down_revision = "a3de25dc367b"
branch_labels = None
depends_on = None


PERMISSIONS = (
    ("*:*", "*", "*", "All permissions"),
    ("user:self", "user", "self", "Read own profile"),
    ("employee:read", "employee", "read", "Read employees"),
    ("employee:create", "employee", "create", "Create employees"),
    ("employee:update", "employee", "update", "Update employees"),
    ("department:read", "department", "read", "Read departments"),
    ("department:create", "department", "create", "Create departments"),
    ("department:update", "department", "update", "Update departments"),
    ("designation:read", "designation", "read", "Read designations"),
    ("designation:create", "designation", "create", "Create designations"),
    ("designation:update", "designation", "update", "Update designations"),
    ("branch:read", "branch", "read", "Read branches"),
    ("branch:create", "branch", "create", "Create branches"),
    ("branch:update", "branch", "update", "Update branches"),
    ("attendance:self", "attendance", "self", "Manage own attendance"),
    ("attendance:read", "attendance", "read", "Read attendance reports"),
    ("audit:read", "audit", "read", "Read audit logs"),
    ("rbac:manage", "rbac", "manage", "Manage roles and permissions"),
)

ROLE_PERMISSIONS = {
    "admin": ("*:*",),
    "hr": (
        "employee:read", "employee:create", "employee:update",
        "department:read", "department:create", "department:update",
        "designation:read", "designation:create", "designation:update",
        "branch:read", "branch:create", "branch:update", "attendance:read", "audit:read",
    ),
    "manager": ("employee:read", "department:read", "attendance:read"),
    "employee": ("user:self", "attendance:self"),
    "user": ("user:self", "attendance:self"),
}


def upgrade() -> None:
    bind = op.get_bind()
    # Existing deployments were bootstrapped with create_all; checkfirst keeps
    # their data and creates any application tables missing from a fresh DB.
    Base.metadata.create_all(bind=bind, checkfirst=True)
    bind.execute(sa.text(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS "
        "is_superuser BOOLEAN NOT NULL DEFAULT FALSE"
    ))
    bind.execute(sa.text(
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMPTZ"
    ))

    for name, display_name in (
        ("admin", "Administrator"), ("hr", "Human Resources"),
        ("manager", "Manager"), ("employee", "Employee"), ("user", "User"),
    ):
        bind.execute(sa.text(
            "INSERT INTO roles (name, display_name, is_system) "
            "VALUES (:name, :display_name, TRUE) ON CONFLICT (name) DO NOTHING"
        ), {"name": name, "display_name": display_name})

    for code, module, action, description in PERMISSIONS:
        bind.execute(sa.text(
            "INSERT INTO permissions (code, module, action, description) "
            "VALUES (:code, :module, :action, :description) "
            "ON CONFLICT (code) DO NOTHING"
        ), {"code": code, "module": module, "action": action, "description": description})

    for role_name, permission_codes in ROLE_PERMISSIONS.items():
        for permission_code in permission_codes:
            bind.execute(sa.text(
                "INSERT INTO role_permissions (role_id, permission_id) "
                "SELECT r.id, p.id FROM roles r CROSS JOIN permissions p "
                "WHERE r.name = :role_name AND p.code = :permission_code "
                "ON CONFLICT DO NOTHING"
            ), {"role_name": role_name, "permission_code": permission_code})

    # Map legacy role strings to their equivalent RBAC role without removing
    # the old column, which older tokens and integrations may still read.
    bind.execute(sa.text(
        "INSERT INTO user_roles (user_id, role_id) "
        "SELECT u.id, r.id FROM users u JOIN roles r "
        "ON r.name = CASE WHEN u.role IN ('admin','hr','manager','employee') "
        "THEN u.role ELSE 'user' END ON CONFLICT DO NOTHING"
    ))


def downgrade() -> None:
    # This is the baseline for databases previously initialized with create_all.
    # Keep existing tables and seeded role data to avoid destructive rollback.
    pass
