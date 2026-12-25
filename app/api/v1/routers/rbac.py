from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_permission
from app.models import Permission, Role, User
from app.schemas.common import Page
from app.schemas.rbac import PermissionCreate, PermissionRead, RoleCreate, RoleRead, RoleUpdate
from app.services.common import commit_audited, paginate
from database import get_db

# ভূমিকা ও অনুমতি পরিচালনার endpoint রাখে।
router = APIRouter(tags=["roles and permissions"])


def role_view(role: Role) -> dict:
    return {
        "id": role.id, "name": role.name, "display_name": role.display_name,
        "description": role.description, "is_system": role.is_system,
        "permission_ids": [permission.id for permission in role.permissions],
    }


@router.get("/permissions", response_model=Page[PermissionRead])
async def list_permissions(limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                           _actor: User = Depends(require_permission("rbac:manage")),
                           db: AsyncSession = Depends(get_db)):
    return await paginate(db, Permission, limit, offset)


@router.post("/permissions", response_model=PermissionRead, status_code=201)
async def create_permission(payload: PermissionCreate,
                            actor: User = Depends(require_permission("rbac:manage")),
                            db: AsyncSession = Depends(get_db)):
    item = Permission(**payload.model_dump())
    return await commit_audited(db, item, user_id=actor.id, action="CREATE", entity="permission")


@router.get("/roles", response_model=Page[RoleRead])
async def list_roles(limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0),
                     _actor: User = Depends(require_permission("rbac:manage")),
                     db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).select_from(Role))
    result = await db.scalars(
        select(Role).options(selectinload(Role.permissions)).order_by(Role.id).offset(offset).limit(limit)
    )
    return {"items": [role_view(role) for role in result], "total": total or 0,
            "limit": limit, "offset": offset}


@router.post("/roles", response_model=RoleRead, status_code=201)
async def create_role(payload: RoleCreate, actor: User = Depends(require_permission("rbac:manage")),
                      db: AsyncSession = Depends(get_db)):
    permissions = list(await db.scalars(select(Permission).where(Permission.id.in_(payload.permission_ids))))
    if len(permissions) != len(set(payload.permission_ids)):
        raise HTTPException(status_code=422, detail="এক বা একাধিক অনুমতির আইডি পাওয়া যায়নি।")
    role = Role(name=payload.name, display_name=payload.display_name,
                description=payload.description, permissions=permissions)
    await commit_audited(db, role, user_id=actor.id, action="CREATE", entity="role")
    await db.refresh(role, attribute_names=["permissions"])
    return role_view(role)


@router.patch("/roles/{role_id}", response_model=RoleRead)
async def update_role(role_id: int, payload: RoleUpdate,
                      actor: User = Depends(require_permission("rbac:manage")),
                      db: AsyncSession = Depends(get_db)):
    role = await db.scalar(select(Role).options(selectinload(Role.permissions)).where(Role.id == role_id))
    if role is None:
        raise HTTPException(status_code=404, detail="ভূমিকাটি খুঁজে পাওয়া যায়নি।")
    changes = payload.model_dump(exclude_unset=True)
    permission_ids = changes.pop("permission_ids", None)
    for key, value in changes.items():
        setattr(role, key, value)
    if permission_ids is not None:
        permissions = list(await db.scalars(select(Permission).where(Permission.id.in_(permission_ids))))
        if len(permissions) != len(set(permission_ids)):
            raise HTTPException(status_code=422, detail="এক বা একাধিক অনুমতির আইডি পাওয়া যায়নি।")
        role.permissions = permissions
        changes["permission_ids"] = permission_ids
    await commit_audited(db, role, user_id=actor.id, action="UPDATE", entity="role", changes=changes)
    await db.refresh(role, attribute_names=["permissions"])
    return role_view(role)


@router.delete("/roles/{role_id}", status_code=204)
async def delete_role(role_id: int, actor: User = Depends(require_permission("rbac:manage")),
                      db: AsyncSession = Depends(get_db)):
    role = await db.scalar(
        select(Role).options(selectinload(Role.users), selectinload(Role.permissions)).where(Role.id == role_id)
    )
    if role is None:
        raise HTTPException(status_code=404, detail="ভূমিকাটি খুঁজে পাওয়া যায়নি।")
    if role.is_system or role.users:
        raise HTTPException(status_code=409, detail="সিস্টেমের বা ব্যবহারকারীর সঙ্গে যুক্ত ভূমিকা মুছে ফেলা যাবে না।")
    db.add(role)
    from app.services.audit import record_audit
    record_audit(db, user_id=actor.id, action="DELETE", entity="role", entity_id=role.id)
    role.permissions = []
    await db.delete(role)
    await db.commit()
    return Response(status_code=204)
