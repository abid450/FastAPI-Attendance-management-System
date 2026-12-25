from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.models import Attendance, Employee, User
from app.schemas.attendance import AdminAttendanceSummary, AttendanceRange, AttendanceRead
from app.schemas.common import Page
from app.services.attendance import (
    attendance_range, duration_minutes, employee_for_user, employee_timezone, hours_worked, punch_in, punch_out,
)
from database import get_db

# চেক-ইন, চেক-আউট ও হাজিরা রিপোর্টের endpoint রাখে।
router = APIRouter(prefix="/attendance", tags=["attendance"])
REPORT_TIMEZONE = ZoneInfo("Asia/Dhaka")


@router.get("/me", response_model=AttendanceRange)
async def my_attendance(
    start_date: date | None = None, end_date: date | None = None,
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
):
    employee = await employee_for_user(db, user)
    today = datetime.now(employee_timezone(employee)).date()
    start = start_date or today.replace(day=1)
    end = end_date or today
    days = await attendance_range(db, employee, start, end)
    return {
        "start_date": start,
        "end_date": end,
        "timezone": employee_timezone(employee).key,
        "days": days,
    }


@router.post("/check-in", response_model=AttendanceRead, status_code=201)
async def check_in(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee = await employee_for_user(db, user)
    record = await punch_in(db, employee, user.id)
    return {**record.__dict__, "hours_worked": hours_worked(record), "duration_minutes": duration_minutes(record)}


@router.post("/check-out", response_model=AttendanceRead)
async def check_out(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    employee = await employee_for_user(db, user)
    record = await punch_out(db, employee, user.id)
    return {**record.__dict__, "hours_worked": hours_worked(record), "duration_minutes": duration_minutes(record)}


@router.get("/admin-summary", response_model=AdminAttendanceSummary)
async def admin_attendance_summary(
    year: int | None = Query(None, ge=2000, le=2100),
    month: int | None = Query(None, ge=1, le=12),
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    # Admin-er company-wide monthly KPI o daily chart data toiri kore.
    today = datetime.now(REPORT_TIMEZONE).date()
    selected_year, selected_month = year or today.year, month or today.month
    start = date(selected_year, selected_month, 1)
    month_end = date(selected_year, selected_month, monthrange(selected_year, selected_month)[1])
    end = min(month_end, today)
    active_employees = await db.scalar(
        select(func.count(Employee.id)).where(Employee.status == "active")
    ) or 0

    records = []
    if start <= end:
        records = list(await db.scalars(
            select(Attendance)
            .where(Attendance.work_date >= start, Attendance.work_date <= end)
            .where(Attendance.check_in_at.is_not(None))
            .order_by(Attendance.work_date)
        ))
    daily_map: dict[date, dict[str, float | int]] = {}
    for record in records:
        item = daily_map.setdefault(
            record.work_date, {"checkins": 0, "late_checkins": 0, "hours_worked": 0.0}
        )
        item["checkins"] += 1
        item["late_checkins"] += int(record.status == "late")
        item["hours_worked"] += hours_worked(record) or 0.0

    daily = []
    current = start
    while current <= end:
        totals = daily_map.get(current, {"checkins": 0, "late_checkins": 0, "hours_worked": 0.0})
        daily.append({"work_date": current, **totals})
        current += timedelta(days=1)
    return {
        "year": selected_year,
        "month": selected_month,
        "active_employees": active_employees,
        "checkins": len(records),
        "late_checkins": sum(record.status == "late" for record in records),
        "total_hours": round(sum(hours_worked(record) or 0.0 for record in records), 2),
        "total_minutes": sum(duration_minutes(record) or 0 for record in records),
        "daily": daily,
    }


@router.get("", response_model=Page[AttendanceRead])
async def list_attendance(
    employee_id: int | None = None,
    search: str | None = Query(None, max_length=120),
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    _admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if employee_id is not None:
        filters.append(Attendance.employee_id == employee_id)
    if search and search.strip():
        term = search.strip()
        pattern = f"%{term}%"
        search_filters = [
            Employee.employee_code.ilike(pattern),
            Employee.first_name.ilike(pattern),
            Employee.last_name.ilike(pattern),
            func.concat(Employee.first_name, " ", Employee.last_name).ilike(pattern),
            User.email.ilike(pattern),
        ]
        if term.isdigit():
            search_filters.extend([Employee.id == int(term), Employee.user_id == int(term)])
        filters.append(or_(*search_filters))
    if start_date is not None:
        filters.append(Attendance.work_date >= start_date)
    if end_date is not None:
        filters.append(Attendance.work_date <= end_date)
    if start_date is not None and end_date is not None and start_date > end_date:
        raise HTTPException(status_code=422, detail="শুরুর তারিখ শেষ তারিখের পরে হতে পারবে না।")
    count = await db.scalar(
        select(func.count(Attendance.id)).select_from(Attendance).join(Employee).join(User, Employee.user_id == User.id).where(*filters)
    )
    result = await db.execute(
        select(Attendance, Employee, User)
        .select_from(Attendance)
        .join(Employee, Attendance.employee_id == Employee.id)
        .join(User, Employee.user_id == User.id)
        .where(*filters)
        .order_by(Attendance.work_date.desc(), Attendance.id.desc())
        .offset(offset)
        .limit(limit)
    )
    items = []
    for record, employee, user in result.all():
        items.append({
            **record.__dict__,
            "hours_worked": hours_worked(record),
            "duration_minutes": duration_minutes(record),
            "employee_name": employee.full_name,
            "employee_code": employee.employee_code,
            "employee_email": user.email,
        })
    return {"items": items, "total": count or 0, "limit": limit, "offset": offset}
