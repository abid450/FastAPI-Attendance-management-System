from datetime import date, datetime, timezone

from app.models.attendance import Attendance
from app.services.attendance import checkin_status, hours_worked, is_weekend, missing_day_status


def test_friday_and_saturday_are_weekends():
    assert is_weekend(date(2026, 12, 11))
    assert is_weekend(date(2026, 12, 12))
    assert not is_weekend(date(2026, 12, 13))


def test_hours_worked_uses_recorded_timestamps():
    record = Attendance(
        check_in_at=datetime(2026, 12, 10, 2, tzinfo=timezone.utc),
        check_out_at=datetime(2026, 12, 10, 10, 30, tzinfo=timezone.utc),
    )
    assert hours_worked(record) == 8.5


def test_hours_worked_is_empty_until_checkout():
    record = Attendance(check_in_at=datetime(2026, 12, 10, 2, tzinfo=timezone.utc))
    assert hours_worked(record) is None


def test_late_cutoff_is_after_ten_local_time():
    assert checkin_status(datetime(2026, 12, 10, 10, 0)) == "present"
    assert checkin_status(datetime(2026, 12, 10, 10, 1)) == "late"


def test_missing_workdays_are_absent_only_after_the_day_passes():
    assert missing_day_status(date(2026, 12, 9), date(2026, 12, 10)) == "absent"
    assert missing_day_status(date(2026, 12, 10), date(2026, 12, 10)) == "pending"
    assert missing_day_status(date(2026, 12, 11), date(2026, 12, 10)) == "holiday"
