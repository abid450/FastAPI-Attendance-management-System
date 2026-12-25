from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.models import Department, User
from app.schemas.common import Page
from app.schemas.organization import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.services.common import commit_audited, get_or_404, paginate
from database import get_db

# বিভাগ ব্যবস্থাপনার endpoint রাখে।
router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("", response_model=Page[DepartmentRead])
async def list_departments(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                           _actor: User = Depends(require_permission("department:read")),
                           db: AsyncSession = Depends(get_db)):
    return await paginate(db, Department, limit, offset)


@router.post("", response_model=DepartmentRead, status_code=201)
async def create_department(payload: DepartmentCreate,
                            actor: User = Depends(require_permission("department:create")),
                            db: AsyncSession = Depends(get_db)):
    item = Department(**payload.model_dump())
    return await commit_audited(db, item, user_id=actor.id, action="CREATE", entity="department")


@router.get("/{item_id}", response_model=DepartmentRead)
async def read_department(item_id: int, _actor: User = Depends(require_permission("department:read")),
                          db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Department, item_id)


@router.patch("/{item_id}", response_model=DepartmentRead)
async def update_department(item_id: int, payload: DepartmentUpdate,
                            actor: User = Depends(require_permission("department:update")),
                            db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Department, item_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(item, key, value)
    return await commit_audited(db, item, user_id=actor.id, action="UPDATE", entity="department", changes=changes)


@router.delete("/{item_id}", status_code=204)
async def deactivate_department(item_id: int,
                                actor: User = Depends(require_permission("department:update")),
                                db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Department, item_id)
    item.is_active = False
    await commit_audited(db, item, user_id=actor.id, action="DEACTIVATE", entity="department")
    return Response(status_code=204)
