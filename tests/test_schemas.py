import pytest
from pydantic import ValidationError

from app.schemas.auth import SignupRequest
from app.schemas.rbac import PermissionCreate


def signup(**overrides):
    payload = {
        "first_name": "Amin",
        "last_name": "Uddin",
        "phone": "01712345678",
        "email": "amin@example.com",
        "password": "Correct-Horse-42",
        "confirm_password": "Correct-Horse-42",
    }
    payload.update(overrides)
    return SignupRequest(**payload)


def test_phone_numbers_are_normalized_to_local_format():
    assert signup(phone="+880 1712-345678").phone == "01712345678"


def test_signup_rejects_mismatched_passwords():
    with pytest.raises(ValidationError):
        signup(confirm_password="different-password")


def test_signup_rejects_invalid_bangladesh_phone():
    with pytest.raises(ValidationError):
        signup(phone="01234567890")


def test_permission_code_matches_module_action_convention():
    PermissionCreate(code="employee:read", module="employee", action="read")
    with pytest.raises(ValidationError):
        PermissionCreate(code="not a permission", module="employee", action="read")
