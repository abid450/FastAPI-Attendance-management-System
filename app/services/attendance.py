from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Attendance, Employee, User
from app.services.audit import record_audit

LATE_AFTER = time(9, 30)
DEFAULT_TIMEZONE = "Asia/Dhaka"


# কর্মীর শাখার টাইমজোন ধরে হাজিরা নিয়ম কার্যকর করে।
async def employee_for_user(db: AsyncSession, user: User) -> Employee:
    employee = await db.scalar(
        select(Employee).options(selectinload(Employee.branch), selectinload(Employee.user)).where(Employee.user_id == user.id)
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="এই অ্যাকাউন্টের সঙ্গে কোনো কর্মী প্রোফাইল যুক্ত নেই।")
    if employee.status != "active":
        raise HTTPException(status_code=403, detail="কর্মী অ্যাকাউন্টটি সক্রিয় নয়।")
    return employee


def employee_timezone(employee: Employee) -> ZoneInfo:
    try:
        return ZoneInfo(DEFAULT_TIMEZONE)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(status_code=422, detail="কর্মীর শাখার টাইমজোন সঠিকভাবে সেট করা নেই।") from exc


def is_weekend(work_date: date) -> bool:
    return work_date.weekday() in (4, 5)  # Friday and Saturday


def checkin_status(local_now: datetime) -> str:
    return "late" if local_now.time().replace(tzinfo=None) > LATE_AFTER else "present"


def missing_day_status(work_date: date, today: date) -> str:
    if is_weekend(work_date):
        return "holiday"
    return "absent" if work_date < today else "pending"


def hours_worked(record: Attendance | None) -> float | None:
    if record is None or record.check_out_at is None:
        return None
    seconds = (record.check_out_at - record.check_in_at).total_seconds()
    return round(max(seconds, 0) / 3600, 2)


def duration_minutes(record: Attendance | None) -> int | None:
    if record is None or record.check_in_at is None or record.check_out_at is None:
        return None
    return max(0, int((record.check_out_at - record.check_in_at).total_seconds() // 60))


async def punch_in(db: AsyncSession, employee: Employee, actor_id: int) -> Attendance:
    now = datetime.now(timezone.utc)
    local_now = now.astimezone(employee_timezone(employee))
    work_date = local_now.date()
    if is_weekend(work_date):
        raise HTTPException(status_code=409, detail="শুক্রবার ও শনিবার হাজিরা নির্ধারিত নয়।")

    record = await db.scalar(select(Attendance).where(
        Attendance.employee_id == employee.id, Attendance.work_date == work_date
    ))
    if record is not None and record.status != "absent":
        raise HTTPException(status_code=409, detail="আজকের হাজিরা ইতিমধ্যে চেক-ইন করা হয়েছে।")

    if record is None:
        record = Attendance(employee_id=employee.id, work_date=work_date)
    record.check_in_at = now
    record.status = checkin_status(local_now)
    try:
        db.add(record)
        await db.flush()
        record_audit(db, user_id=actor_id, action="CHECK_IN", entity="attendance",
                     entity_id=record.id, changes={"work_date": work_date.isoformat()})
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="আজকের হাজিরা ইতিমধ্যে চেক-ইন করা হয়েছে।") from exc
    await db.refresh(record)
    if record.status == "late":
        try:
            from task.tasks import send_late_attendance_email
            send_late_attendance_email.delay(employee.user.email, employee.first_name, work_date.isoformat())
        except Exception:
            import logging
            logging.getLogger(__name__).exception("Could not enqueue late attendance email")
    return record


async def punch_out(db: AsyncSession, employee: Employee, actor_id: int) -> Attendance:
    local_today = datetime.now(employee_timezone(employee)).date()
    record = await db.scalar(select(Attendance).where(
        Attendance.employee_id == employee.id, Attendance.work_date == local_today
    ).with_for_update())
    if record is None:
        raise HTTPException(status_code=409, detail="চেক-আউটের আগে চেক-ইন করুন।")
    if record.check_out_at is not None:
        raise HTTPException(status_code=409, detail="আজকের হাজিরা ইতিমধ্যে চেক-আউট করা হয়েছে।")

    now = datetime.now(timezone.utc)
    if now <= record.check_in_at:
        raise HTTPException(status_code=409, detail="চেক-আউটের সময় চেক-ইনের সময়ের পরে হতে হবে।")
    record.check_out_at = now
    db.add(record)
    record_audit(db, user_id=actor_id, action="CHECK_OUT", entity="attendance", entity_id=record.id,
                 changes={"work_date": local_today.isoformat()})
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(status_code=409, detail="হাজিরার তথ্য হালনাগাদ করা যায়নি।") from exc
    await db.refresh(record)
    return record


async def attendance_range(db: AsyncSession, employee: Employee, start: date, end: date):
    if start > end:
        raise HTTPException(status_code=422, detail="শুরুর তারিখ শেষ তারিখের পরে হতে পারবে না।")
    if (end - start).days > 365:
        raise HTTPException(status_code=422, detail="তারিখের পরিসর ৩৬৬ দিনের বেশি হতে পারবে না।")

    zone = employee_timezone(employee)
    today = datetime.now(zone).date()
    result = await db.scalars(select(Attendance).where(
        Attendance.employee_id == employee.id,
        Attendance.work_date >= start,
        Attendance.work_date <= end,
    ))
    records = {record.work_date: record for record in result}

    days = []
    current = start
    while current <= min(end, today):
        record = records.get(current)
        if record:
            days.append({
                "work_date": current, "status": record.status,
                "check_in_at": record.check_in_at, "check_out_at": record.check_out_at,
                "hours_worked": hours_worked(record),
                "duration_minutes": duration_minutes(record),
            })
        else:
            days.append({
                "work_date": current,
                "status": missing_day_status(current, today),
                "check_in_at": None, "check_out_at": None, "hours_worked": None,
                "duration_minutes": None,
            })
        current += timedelta(days=1)
    return days
