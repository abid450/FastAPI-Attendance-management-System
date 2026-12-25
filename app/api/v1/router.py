from fastapi import APIRouter

from app.api.v1.routers import (
    attendance,
    audit_logs,
    auth,
    branches,
    departments,
    designations,
    employees,
    rbac,
    users,
)

api_router = APIRouter()
for module in (auth, users, employees, departments, designations, branches,
               attendance, rbac, audit_logs):
    api_router.include_router(module.router)
