from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqladmin.authentication import AuthenticationBackend
from starlette.requests import Request

from app.models import User
from database import AsyncSessionLocal
from security import verify_password


class AdminAuth(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        email = form.get("username")
        password = form.get("password")
        if not email or not password:
            return False

        async with AsyncSessionLocal() as db:
            user = await db.scalar(
                select(User).options(selectinload(User.roles)).where(User.email == email)
            )
            if user is None or not user.is_active or not user.is_verified:
                return False
            allowed = user.is_superuser or any(role.name in {"admin", "hr"} for role in user.roles)
            if not allowed or not verify_password(password, user.hashed_password):
                return False
            request.session.update({"admin_user_id": user.id})
            return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return "admin_user_id" in request.session
