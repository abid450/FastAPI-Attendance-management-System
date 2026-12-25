"""Application SQLAlchemy models, imported together for mapper registration."""

from app.models.audit_log import AuditLog
from app.models.attendance import Attendance
from app.models.branch import Branch
from app.models.department import Department
from app.models.designation import Designation
from app.models.employee import Employee
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User

__all__ = [
    "AuditLog",
    "Attendance",
    "Branch",
    "Department",
    "Designation",
    "Employee",
    "Permission",
    "Role",
    "User",
]
