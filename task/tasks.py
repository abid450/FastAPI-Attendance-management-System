# task/tasks.py
import asyncio
import logging

from task.celery import celery_app
from email_service import (
    send_email_async, build_otp_html, build_welcome_html, build_employee_credentials_html,
)
from config import settings
from datetime import date, datetime
from zoneinfo import ZoneInfo
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models import Attendance, Employee

logger = logging.getLogger(__name__)

# Shared retry policy: Celery retries automatically with exponential backoff,
# so the task body only has to log and re-raise on failure.
RETRY = dict(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
)


def _send(to: str, subject: str, html: str, text: str = "") -> None:
    asyncio.run(send_email_async(to=to, subject=subject, html_body=html, text_body=text))


@celery_app.task(name="tasks.send_late_attendance_email", max_retries=3, default_retry_delay=20, **RETRY)
def send_late_attendance_email(self, to_email: str, first_name: str, work_date: str):
    subject = "Late check-in notification"
    text = f"Hello {first_name}, your check-in on {work_date} was after 9:30 AM Bangladesh time and has been recorded as late."
    html = f"<p>Hello {first_name},</p><p>Your check-in on {work_date} was after 9:30 AM Bangladesh time and has been recorded as <strong>late</strong>.</p>"
    _send(to_email, subject, html, text)
    return {"status": "sent", "to": to_email}


@celery_app.task(name="tasks.mark_daily_absences", max_retries=3, default_retry_delay=30, **RETRY)
def mark_daily_absences(self):
    async def mark():
        engine = create_async_engine(settings.DATABASE_URL, echo=False)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        today = datetime.now(ZoneInfo("Asia/Dhaka")).date()
        async with sessions() as db:
            employees = await db.scalars(select(Employee).where(
                Employee.status == "active", Employee.join_date <= today,
                (Employee.resign_date.is_(None) | (Employee.resign_date >= today)),
            ))
            count = 0
            for employee in employees:
                exists = await db.scalar(select(Attendance.id).where(
                    Attendance.employee_id == employee.id, Attendance.work_date == today
                ))
                if not exists:
                    db.add(Attendance(employee_id=employee.id, work_date=today, status="absent"))
                    count += 1
            await db.commit()
        await engine.dispose()
        return count
    return {"date": date.today().isoformat(), "marked_absent": asyncio.run(mark())}


@celery_app.task(name="tasks.alert_missing_checkins", max_retries=3, default_retry_delay=30, **RETRY)
def alert_missing_checkins(self):
    async def find_missing():
        engine = create_async_engine(settings.DATABASE_URL, echo=False)
        sessions = async_sessionmaker(engine, expire_on_commit=False)
        today = datetime.now(ZoneInfo("Asia/Dhaka")).date()
        async with sessions() as db:
            employees = await db.scalars(
                select(Employee)
                .where(
                    Employee.status == "active",
                    Employee.join_date <= today,
                    (Employee.resign_date.is_(None) | (Employee.resign_date >= today)),
                    ~select(Attendance.id).where(
                        Attendance.employee_id == Employee.id,
                        Attendance.work_date == today,
                    ).exists(),
                )
                .options(selectinload(Employee.user))
            )
            recipients = [(employee.user.email, employee.first_name) for employee in employees]
        await engine.dispose()
        return recipients, today

    recipients, today = asyncio.run(find_missing())
    for email, first_name in recipients:
        send_missing_checkin_alert.delay(email, first_name, today.isoformat())
    return {"date": today.isoformat(), "alerts_queued": len(recipients)}


@celery_app.task(name="tasks.send_missing_checkin_alert", max_retries=3, default_retry_delay=20, **RETRY)
def send_missing_checkin_alert(self, to_email: str, first_name: str, work_date: str):
    subject = "Check-in reminder: attendance not recorded"
    text = f"Hello {first_name}, your check-in for {work_date} has not been recorded as of 9:30 AM Bangladesh time. Please check in now if you are at work."
    html = (
        f"<p>Hello {first_name},</p><p>Your check-in for {work_date} has not been recorded "
        "as of 9:30 AM Bangladesh time. Please check in now if you are at work.</p>"
    )
    _send(to_email, subject, html, text)
    return {"status": "sent", "to": to_email}


# ------------------------------------------------------------
# 1. OTP email
# ------------------------------------------------------------
@celery_app.task(name="tasks.send_otp_email", max_retries=3, default_retry_delay=15, **RETRY)
def send_otp_email(self, to_email: str, first_name: str, otp: str):
    ttl_min = settings.OTP_TTL_SECONDS // 60
    logger.info("[OTP] task %s started -> %s", self.request.id, to_email)
    try:
        _send(
            to_email,
            f"{settings.APP_NAME} - ইমেইল ভেরিফিকেশন OTP",
            build_otp_html(first_name=first_name, otp=otp, ttl_minutes=ttl_min),
            f"আপনার OTP: {otp}\nমেয়াদ: {ttl_min} মিনিট।",
        )
    except Exception:
        logger.exception("[OTP] failed for %s (attempt %s)", to_email, self.request.retries + 1)
        raise
    logger.info("[OTP] email sent to %s", to_email)
    return {"status": "sent", "to": to_email}


# ------------------------------------------------------------
# 2. Welcome email (after OTP verification)
# ------------------------------------------------------------
@celery_app.task(name="tasks.send_welcome_email", max_retries=2, default_retry_delay=30, **RETRY)
def send_welcome_email(self, to_email: str, first_name: str):
    try:
        _send(
            to_email,
            f"স্বাগতম {settings.APP_NAME}-এ",
            build_welcome_html(first_name),
            f"স্বাগতম {first_name}! আপনার অ্যাকাউন্ট ভেরিফাইড।",
        )
    except Exception:
        logger.exception("[WELCOME] failed for %s", to_email)
        raise
    logger.info("[WELCOME] sent to %s", to_email)
    return {"status": "sent", "to": to_email}


@celery_app.task(name="tasks.send_employee_credentials", max_retries=3, default_retry_delay=20, **RETRY)
def send_employee_credentials(self, to_email: str, first_name: str, employee_code: str, temporary_password: str):
    try:
        _send(
            to_email,
            f"{settings.APP_NAME} - Employee account created",
            build_employee_credentials_html(first_name, employee_code, temporary_password),
            f"Welcome {first_name}. Employee ID: {employee_code}. Temporary password: {temporary_password}",
        )
    except Exception:
        logger.exception("[EMPLOYEE CREDENTIALS] failed for %s", to_email)
        raise
    logger.info("[EMPLOYEE CREDENTIALS] sent to %s", to_email)
    return {"status": "sent", "to": to_email}


# ------------------------------------------------------------
# 3. Generic email
# ------------------------------------------------------------
@celery_app.task(name="tasks.send_generic_email", max_retries=3, default_retry_delay=20, **RETRY)
def send_generic_email(self, to_email: str, subject: str, html_body: str, text_body: str = ""):
    try:
        _send(to_email, subject, html_body, text_body)
    except Exception:
        logger.exception("[GENERIC] failed for %s", to_email)
        raise
    logger.info("[GENERIC] sent '%s' to %s", subject, to_email)
    return {"status": "sent", "to": to_email, "subject": subject}


# ------------------------------------------------------------
# 4. Password reset email
# ------------------------------------------------------------
@celery_app.task(name="tasks.send_password_reset_email", max_retries=3, default_retry_delay=15, **RETRY)
def send_password_reset_email(self, to_email: str, reset_link: str):
    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;
                background:#fff;padding:32px;border-radius:12px;border:1px solid #d3ded9">
      <h2 style="color:#0b6e4f;margin:0 0 16px">পাসওয়ার্ড রিসেট</h2>
      <p style="color:#10231e;line-height:1.6">
        নিচের বাটনে ক্লিক করে পাসওয়ার্ড রিসেট করুন। লিংকটি ১৫ মিনিটের জন্য বৈধ।
      </p>
      <div style="text-align:center;margin:28px 0">
        <a href="{reset_link}" style="display:inline-block;background:#0b6e4f;color:#fff;
           text-decoration:none;padding:12px 28px;border-radius:8px;font-weight:600">
          পাসওয়ার্ড রিসেট করুন
        </a>
      </div>
      <p style="color:#8fa69d;font-size:12px">
        আপনি যদি অনুরোধ না করে থাকেন, এই ইমেইল উপেক্ষা করুন।
      </p>
    </div>
    """
    try:
        _send(to_email, "পাসওয়ার্ড রিসেট লিংক", html, f"রিসেট লিংক: {reset_link}")
    except Exception:
        logger.exception("[RESET] failed for %s", to_email)
        raise
    logger.info("[RESET] sent to %s", to_email)
    return {"status": "sent", "to": to_email}
