from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.models import Branch, User
from app.schemas.common import Page
from app.schemas.organization import BranchCreate, BranchRead, BranchUpdate
from app.services.common import commit_audited, get_or_404, paginate
from database import get_db

# শাখা ব্যবস্থাপনার endpoint রাখে।
router = APIRouter(prefix="/branches", tags=["branches"])


@router.get("", response_model=Page[BranchRead])
async def list_branches(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                        _actor: User = Depends(require_permission("branch:read")),
                        db: AsyncSession = Depends(get_db)):
    return await paginate(db, Branch, limit, offset)


@router.post("", response_model=BranchRead, status_code=201)
async def create_branch(payload: BranchCreate, actor: User = Depends(require_permission("branch:create")),
                        db: AsyncSession = Depends(get_db)):
    item = Branch(**payload.model_dump())
    return await commit_audited(db, item, user_id=actor.id, action="CREATE", entity="branch")


@router.get("/{item_id}", response_model=BranchRead)
async def read_branch(item_id: int, _actor: User = Depends(require_permission("branch:read")),
                      db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Branch, item_id)


@router.patch("/{item_id}", response_model=BranchRead)
async def update_branch(item_id: int, payload: BranchUpdate,
                        actor: User = Depends(require_permission("branch:update")),
                        db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Branch, item_id)
    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(item, key, value)
    return await commit_audited(db, item, user_id=actor.id, action="UPDATE", entity="branch", changes=changes)


@router.delete("/{item_id}", status_code=204)
async def deactivate_branch(item_id: int, actor: User = Depends(require_permission("branch:update")),
                            db: AsyncSession = Depends(get_db)):
    item = await get_or_404(db, Branch, item_id)
    item.is_active = False
    await commit_audited(db, item, user_id=actor.id, action="DEACTIVATE", entity="branch")
    return Response(status_code=204)
