from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.models import Designation, User
from app.schemas.common import Page
from app.schemas.organization import DesignationCreate, DesignationRead, DesignationUpdate
from app.services.common import commit_audited, get_or_404, paginate
from database import get_db

# পদবি ব্যবস্থাপনার endpoint রাখে।
router = APIRouter(prefix="/designations", tags=["designations"])


@router.get("", response_model=Page[DesignationRead])
async def list_designations(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                            department_id: int | None = None,
                            _actor: User = Depends(require_permission("designation:read")),
                            db: AsyncSession = Depends(get_db)):
    filters = (Designation.department_id == department_id,) if department_id is not None else ()
    return await paginate(db, Designation, limit, offset, *filters)


@router.post("", response_model=DesignationRead, status_code=201)
async def create_designation(payload: DesignationCreate,
                             actor: User = Depends(require_permission("designation:create")),
                             db: AsyncSession = Depends(get_db)):
    item = Designation(**payload.model_dump())
    return await commit_audited(db, item, user_id=actor.id, action="CREATE", entity="designation")


@router.get("/{item_id}", response_model=DesignationRead)
async def read_designation(item_id: int,
                           _actor: User = Depends(require_permission("designation:read")),
                           db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Designation, item_id)


@router.patch("/{item_id}", response_model=DesignationRead)
async def update_designation(item_id: int, payload: DesignationUpdate,
                             actor: User = Depends(require_permission("designation:update")),
                             db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Designation, item_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(item, key, value)
    return await commit_audited(db, item, user_id=actor.id, action="UPDATE", entity="designation", changes=changes)


@router.delete("/{item_id}", status_code=204)
async def deactivate_designation(item_id: int,
                                 actor: User = Depends(require_permission("designation:update")),
                                 db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Designation, item_id)
    item.is_active = False
    await commit_audited(db, item, user_id=actor.id, action="DEACTIVATE", entity="designation")
    return Response(status_code=204)
