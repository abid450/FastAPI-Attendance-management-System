from sqladmin import ModelView

from app.models import (
    Attendance, AuditLog, Branch, Department, Designation, Employee,
    Permission, Role, User,
)


class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    column_list = [User.id, User.email, User.first_name, User.last_name, User.is_active, User.is_verified]
    column_searchable_list = [User.email, User.first_name, User.last_name]
    column_details_exclude_list = [User.hashed_password]
    form_excluded_columns = [User.hashed_password, User.roles, User.employee]
    can_create = False
    can_edit = False
    # SQLAdmin-এ ব্যবহারকারী মুছে ফেলার অপশন দেখায়।
    can_delete = True


class EmployeeAdmin(ModelView, model=Employee):
    name_plural = "Employees"
    column_list = [Employee.id, Employee.employee_code, Employee.first_name, Employee.last_name,
                   Employee.join_date, Employee.status]
    column_searchable_list = [Employee.employee_code, Employee.first_name, Employee.last_name]
    column_sortable_list = [Employee.join_date, Employee.employee_code, Employee.status]
    column_default_sort = [(Employee.join_date, True)]
    page_size = 25
    form_excluded_columns = [Employee.created_at, Employee.updated_at, Employee.subordinates]


class DepartmentAdmin(ModelView, model=Department):
    name_plural = "Departments"
    column_list = [Department.id, Department.name, Department.code, Department.branch_id, Department.is_active]
    column_searchable_list = [Department.name, Department.code]


class DesignationAdmin(ModelView, model=Designation):
    name_plural = "Designations"
    column_list = [Designation.id, Designation.name, Designation.code, Designation.department_id, Designation.is_active]
    column_searchable_list = [Designation.name, Designation.code]


class BranchAdmin(ModelView, model=Branch):
    name_plural = "Branches"
    column_list = [Branch.id, Branch.name, Branch.code, Branch.city, Branch.timezone, Branch.is_active]
    column_searchable_list = [Branch.name, Branch.code]


class RoleAdmin(ModelView, model=Role):
    name_plural = "Roles"
    column_list = [Role.id, Role.name, Role.display_name, Role.is_system]
    can_create = False
    can_edit = False
    can_delete = False


class PermissionAdmin(ModelView, model=Permission):
    name_plural = "Permissions"
    column_list = [Permission.id, Permission.code, Permission.module, Permission.action]
    can_create = False
    can_edit = False
    can_delete = False


class AttendanceAdmin(ModelView, model=Attendance):
    name_plural = "Attendance"
    column_list = [Attendance.id, Attendance.employee_id, Attendance.work_date,
                   Attendance.check_in_at, Attendance.check_out_at, Attendance.status]
    can_create = False
    can_edit = False
    can_delete = False


class AuditLogAdmin(ModelView, model=AuditLog):
    name_plural = "Audit Logs"
    column_list = [AuditLog.id, AuditLog.user_id, AuditLog.action, AuditLog.entity,
                   AuditLog.entity_id, AuditLog.created_at]
    can_create = False
    can_edit = False
    can_delete = False
