from datetime import date, datetime
from typing import Literal

from pydantic import ConfigDict, EmailStr, Field, model_validator

from app.schemas.common import ORMModel


class EmployeeCreate(ORMModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "email": "employee@example.com",
                "employee_code": "EMP-2026-001",
                "first_name": "Amina",
                "last_name": "Rahman",
                "phone": "+880171000",
                "join_date": "2026-12-23",
                "employment_type": "permanent",
                "status": "active",
            }
        },
    )
    user_id: int | None = None
    email: EmailStr | None = None
    employee_code: str = Field(min_length=1, max_length=20)
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=10)
    blood_group: str | None = Field(default=None, max_length=5)
    address: str | None = None
    photo_url: str | None = Field(default=None, max_length=255)
    department_id: int | None = None
    designation_id: int | None = None
    branch_id: int | None = None
    manager_id: int | None = None
    employment_type: Literal["permanent", "contract", "intern"] = "permanent"
    join_date: date
    resign_date: date | None = None
    status: Literal["active", "suspended", "resigned", "terminated"] = "active"

    @model_validator(mode="after")
    def account_details_required(self):
        if self.user_id is None and self.email is None:
            raise ValueError("Provide an existing user_id or an email to create an employee login.")
        if self.user_id is not None and self.email is not None:
            raise ValueError("Use either user_id or email, not both.")
        return self


class EmployeeUpdate(ORMModel):
    employee_code: str | None = Field(default=None, min_length=1, max_length=20)
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    phone: str | None = Field(default=None, max_length=20)
    date_of_birth: date | None = None
    gender: str | None = Field(default=None, max_length=10)
    blood_group: str | None = Field(default=None, max_length=5)
    address: str | None = None
    photo_url: str | None = Field(default=None, max_length=255)
    department_id: int | None = None
    designation_id: int | None = None
    branch_id: int | None = None
    manager_id: int | None = None
    employment_type: Literal["permanent", "contract", "intern"] | None = None
    join_date: date | None = None
    resign_date: date | None = None
    status: Literal["active", "suspended", "resigned", "terminated"] | None = None


class EmployeeRead(ORMModel):
    id: int
    user_id: int
    employee_code: str
    first_name: str
    last_name: str
    phone: str | None
    department_id: int | None
    designation_id: int | None
    branch_id: int | None
    manager_id: int | None
    employment_type: str
    join_date: date
    resign_date: date | None
    status: str
    created_at: datetime | None


class EmployeeStatusUpdate(ORMModel):
    status: str = Field(pattern=r"^(active|suspended|resigned|terminated)$")
