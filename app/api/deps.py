from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Permission, Role, User
from config import settings
from database import get_db
from security import oauth2_scheme, redis_client


# টোকেন যাচাই করে সক্রিয় ও ভেরিফাইড ব্যবহারকারী ফেরত দেয়।
async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="লগইন টোকেনটি সঠিক নয় অথবা মেয়াদ শেষ হয়েছে।",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "access":
            raise unauthorized
        user_id = int(payload["sub"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise unauthorized

    if await redis_client.get(f"blacklist:{token}"):
        raise unauthorized

    user = await db.get(User, user_id)
    if user is None or not user.is_active or not user.is_verified:
        raise unauthorized
    return user


def require_permission(code: str) -> Callable:
    async def dependency(
        user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
    ) -> User:
        module = code.partition(":")[0]
        accepted_codes = (code, f"{module}:*", "*:*")
        query = select(User.id).where(
            User.id == user.id,
            or_(
                User.is_superuser.is_(True),
                User.roles.any(Role.permissions.any(Permission.code.in_(accepted_codes))),
            ),
        )
        if await db.scalar(query) is None:
            raise HTTPException(status_code=403, detail="এই কাজটি করার অনুমতি আপনার নেই।")
        return user

    return dependency


# Company-wide dashboard data sudhu superuser ba admin role-ke dey.
async def require_admin(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> User:
    query = select(User.id).where(
        User.id == user.id,
        or_(User.is_superuser.is_(True), User.roles.any(Role.name == "admin")),
    )
    if await db.scalar(query) is None:
        raise HTTPException(status_code=403, detail="এই ড্যাশবোর্ড শুধু প্রশাসকের জন্য।")
    return user
