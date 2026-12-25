import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.models import Employee, Role, User
from app.schemas.common import Page
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeStatusUpdate, EmployeeUpdate
from app.services.common import commit_audited, get_or_404, paginate
from database import get_db
from security import get_password_hash

try:
    from task.tasks import send_employee_credentials
except ImportError:
    send_employee_credentials = None

# কর্মী প্রোফাইল তৈরির, দেখার ও হালনাগাদের endpoint রাখে।
router = APIRouter(prefix="/employees", tags=["employees"])


@router.get("", response_model=Page[EmployeeRead])
async def list_employees(
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
    status: str | None = None, department_id: int | None = None,
    _actor: User = Depends(require_permission("employee:read")),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if status:
        filters.append(Employee.status == status)
    if department_id is not None:
        filters.append(Employee.department_id == department_id)
    return await paginate(db, Employee, limit, offset, *filters)


@router.post(
    "",
    response_model=EmployeeRead,
    status_code=201,
    summary="Create an employee and login account",
    description=(
        "Requires an admin access token with employee:create permission. "
        "For a new login account, send email and omit user_id. A temporary password is emailed. "
        "For an existing account, send user_id and omit email."
    ),
)
async def create_employee(
    payload: EmployeeCreate,
    actor: User = Depends(require_permission("employee:create")),
    db: AsyncSession = Depends(get_db),
):
    data = payload.model_dump(exclude={"email", "user_id"})
    temporary_password = None
    if payload.email is not None:
        duplicate_filters = [User.email == str(payload.email)]
        if payload.phone:
            duplicate_filters.append(User.phone == payload.phone)
        existing = await db.scalar(select(User).where(or_(*duplicate_filters)))
        if existing:
            raise HTTPException(status_code=409, detail="An account already exists with this email or phone.")
        temporary_password = secrets.token_urlsafe(18)
        user = User(
            first_name=payload.first_name,
            last_name=payload.last_name,
            phone=payload.phone,
            email=str(payload.email),
            hashed_password=get_password_hash(temporary_password),
            role="user",
            is_active=payload.status == "active",
            is_verified=True,
        )
        default_role = await db.scalar(select(Role).where(Role.name == "user"))
        if default_role:
            user.roles.append(default_role)
        db.add(user)
        await db.flush()
        user_id = user.id
    else:
        user = await db.get(User, payload.user_id)
        if user is None:
            raise HTTPException(status_code=422, detail="The selected user account was not found.")
        if await db.scalar(select(Employee.id).where(Employee.user_id == user.id)):
            raise HTTPException(status_code=409, detail="This user already has an employee profile.")
        user_id = user.id

    employee = Employee(**data, user_id=user_id, created_by=actor.id)
    employee = await commit_audited(db, employee, user_id=actor.id, action="CREATE", entity="employee")
    if temporary_password and send_employee_credentials:
        try:
            send_employee_credentials.delay(
                str(payload.email), payload.first_name, payload.employee_code, temporary_password
            )
        except Exception:
            logging.getLogger(__name__).exception("Could not enqueue employee credential email")
    return employee


@router.get("/{employee_id}", response_model=EmployeeRead)
async def read_employee(
    employee_id: int, _actor: User = Depends(require_permission("employee:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_or_404(db, Employee, employee_id)


@router.patch("/{employee_id}", response_model=EmployeeRead)
async def update_employee(
    employee_id: int, payload: EmployeeUpdate,
    actor: User = Depends(require_permission("employee:update")),
    db: AsyncSession = Depends(get_db),
):
    employee = await get_or_404(db, Employee, employee_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(employee, key, value)
    return await commit_audited(db, employee, user_id=actor.id, action="UPDATE", entity="employee", changes=changes)


@router.patch("/{employee_id}/status", response_model=EmployeeRead)
async def update_employee_status(
    employee_id: int, payload: EmployeeStatusUpdate,
    actor: User = Depends(require_permission("employee:update")),
    db: AsyncSession = Depends(get_db),
):
    employee = await get_or_404(db, Employee, employee_id)
    previous = employee.status
    employee.status = payload.status
    return await commit_audited(
        db, employee, user_id=actor.id, action="UPDATE", entity="employee",
        changes={"status": {"before": previous, "after": payload.status}},
    )
