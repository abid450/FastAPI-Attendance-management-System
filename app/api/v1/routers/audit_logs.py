from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.models import AuditLog, User
from app.schemas.audit import AuditLogRead
from app.schemas.common import Page
from app.services.common import paginate
from database import get_db

router = APIRouter(prefix="/audit-logs", tags=["audit logs"])


@router.get("", response_model=Page[AuditLogRead])
async def list_audit_logs(
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
    entity: str | None = None, user_id: int | None = None,
    from_date: datetime | None = None, to_date: datetime | None = None,
    _actor: User = Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
):
    if from_date and from_date.tzinfo is None:
        raise HTTPException(status_code=422, detail="শুরুর তারিখে টাইমজোন অফসেট দিতে হবে।")
    if to_date and to_date.tzinfo is None:
        raise HTTPException(status_code=422, detail="শেষ তারিখে টাইমজোন অফসেট দিতে হবে।")
    if from_date and to_date and from_date > to_date:
        raise HTTPException(status_code=422, detail="শুরুর তারিখ শেষ তারিখের আগে হতে হবে।")
    filters = []
    if entity:
        filters.append(AuditLog.entity == entity)
    if user_id is not None:
        filters.append(AuditLog.user_id == user_id)
    if from_date:
        filters.append(AuditLog.created_at >= from_date)
    if to_date:
        filters.append(AuditLog.created_at <= to_date)
    return await paginate(db, AuditLog, limit, offset, *filters)
