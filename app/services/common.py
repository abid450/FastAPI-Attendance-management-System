from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


# তালিকা ভাগ করে ফেরত দেয় এবং সাধারণ ডাটাবেস পরিবর্তন সংরক্ষণ করে।
async def paginate(db: AsyncSession, model: Any, limit: int, offset: int, *filters: Any):
    count = await db.scalar(select(func.count()).select_from(model).where(*filters))
    result = await db.scalars(
        select(model).where(*filters).order_by(model.id).offset(offset).limit(limit)
    )
    return {"items": list(result), "total": count or 0, "limit": limit, "offset": offset}


async def get_or_404(db: AsyncSession, model: Any, record_id: int):
    item = await db.get(model, record_id)
    if item is None:
        raise HTTPException(status_code=404, detail="চাওয়া তথ্যটি পাওয়া যায়নি।")
    return item


async def save(db: AsyncSession, item: Any):
    from sqlalchemy.exc import IntegrityError

    db.add(item)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="এই তথ্যের সঙ্গে মিলে যাওয়া রেকর্ড আগে থেকেই আছে।") from exc
    await db.refresh(item)
    return item


async def commit_audited(db: AsyncSession, item: Any, *, user_id: int,
                         action: str, entity: str, changes: dict | None = None):
    from sqlalchemy.exc import IntegrityError

    from app.services.audit import record_audit

    try:
        db.add(item)
        await db.flush()
        record_audit(
            db, user_id=user_id, action=action, entity=entity,
            entity_id=getattr(item, "id", None), changes=changes,
        )
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="এই তথ্যের সঙ্গে মিলে যাওয়া রেকর্ড আগে থেকেই আছে।") from exc
    await db.refresh(item)
    return item


async def update_record(db: AsyncSession, item: Any, data: Any):
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(item, key, value)
    return await save(db, item)
