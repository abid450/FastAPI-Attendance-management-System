import argparse
import asyncio
from getpass import getpass

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.models import Role, User
from database import AsyncSessionLocal
from security import get_password_hash


# SQLAdmin-এর জন্য যাচাইকৃত সুপারইউজার তৈরি করে।
async def create_admin() -> None:
    try:
        email = TypeAdapter(EmailStr).validate_python(input("সুপারইউজারের ইমেইল: ").strip())
    except ValidationError as exc:
        raise SystemExit("সঠিক ইমেইল ঠিকানা লিখুন।") from exc
    password = getpass("পাসওয়ার্ড (কমপক্ষে ৮ অক্ষর): ")
    if not 8 <= len(password) <= 72:
        raise SystemExit("পাসওয়ার্ড ৮ থেকে ৭২ অক্ষরের মধ্যে হতে হবে।")

    async with AsyncSessionLocal() as db:
        existing = await db.scalar(select(User).where(User.email == str(email)))
        if existing:
            raise SystemExit("এই ইমেইলে ব্যবহারকারী আগে থেকেই আছে; নিরাপত্তার জন্য অ্যাকাউন্ট পরিবর্তন করা হবে না।")
        role = await db.scalar(select(Role).where(Role.name == "admin"))
        if role is None:
            raise SystemExit("সিস্টেমের ভূমিকা পাওয়া যায়নি। আগে `alembic upgrade head` চালান।")
        user = User(
            first_name="System",
            last_name="Administrator",
            phone=None,
            email=str(email),
            hashed_password=get_password_hash(password),
            role="admin",
            is_active=True,
            is_verified=True,
            is_superuser=True,
            roles=[role],
        )
        db.add(user)
        await db.commit()
    print(f"সুপারইউজার অ্যাকাউন্ট তৈরি হয়েছে: {email}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Attendance system administration commands")
    parser.add_subparsers(dest="command", required=True).add_parser("create-admin")
    args = parser.parse_args()
    if args.command == "create-admin":
        asyncio.run(create_admin())


if __name__ == "__main__":
    main()
