from datetime import date, datetime

from app.schemas.common import ORMModel


class AttendanceRead(ORMModel):
    id: int | None
    employee_id: int
    work_date: date
    check_in_at: datetime | None
    check_out_at: datetime | None
    status: str
    hours_worked: float | None = None
    duration_minutes: int | None = None
    employee_name: str | None = None
    employee_code: str | None = None
    employee_email: str | None = None


class DailyAttendanceSummary(ORMModel):
    work_date: date
    checkins: int
    late_checkins: int
    hours_worked: float


class AdminAttendanceSummary(ORMModel):
    year: int
    month: int
    active_employees: int
    checkins: int
    late_checkins: int
    total_hours: float
    total_minutes: int
    daily: list[DailyAttendanceSummary]


class AttendanceDay(ORMModel):
    work_date: date
    status: str
    check_in_at: datetime | None = None
    check_out_at: datetime | None = None
    hours_worked: float | None = None
    duration_minutes: int | None = None


class AttendanceRange(ORMModel):
    start_date: date
    end_date: date
    timezone: str
    days: list[AttendanceDay]
