from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_permission
from app.models import Employee, Role, User
from app.schemas.auth import UserMeRead, UserRead, UserRoleAssignment
from app.services.common import commit_audited
from database import get_db

# ব্যবহারকারীর তথ্য ও ভূমিকা ব্যবস্থাপনার endpoint রাখে।
router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMeRead)
async def read_me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user.id))
    employee = await db.scalar(select(Employee).where(Employee.user_id == user.id))
    # UI access rule-er jonno current role o Employee profile ek response-e dey.
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "roles": [role.name for role in user.roles],
        "is_superuser": user.is_superuser,
        "employee_id": employee.id if employee else None,
        "employee_status": employee.status if employee else None,
    }


@router.put("/{user_id}/roles", response_model=UserRead)
async def assign_roles(
    user_id: int,
    payload: UserRoleAssignment,
    actor: User = Depends(require_permission("rbac:manage")),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(select(User).options(selectinload(User.roles)).where(User.id == user_id))
    if user is None:
        raise HTTPException(status_code=404, detail="ব্যবহারকারীকে খুঁজে পাওয়া যায়নি।")
    result = await db.scalars(select(Role).where(Role.id.in_(payload.role_ids)))
    roles = list(result)
    if len(roles) != len(set(payload.role_ids)):
        raise HTTPException(status_code=422, detail="এক বা একাধিক ভূমিকার আইডি পাওয়া যায়নি।")
    user.roles = roles
    user.role = roles[0].name
    return await commit_audited(
        db, user, user_id=actor.id, action="UPDATE", entity="user_roles",
        changes={"role_ids": payload.role_ids},
    )
