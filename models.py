"""Backward-compatible imports for the application's SQLAlchemy models."""

from app.models import (
    AuditLog,
    Branch,
    Department,
    Designation,
    Employee,
    Permission,
    Role,
    User,
)

__all__ = [
    "AuditLog",
    "Branch",
    "Department",
    "Designation",
    "Employee",
    "Permission",
    "Role",
    "User",
]
