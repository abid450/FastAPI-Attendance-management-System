from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator

from app.schemas.common import ORMModel


# প্রতিষ্ঠান, পদবি ও শাখার ইনপুট-আউটপুটের কাঠামো নির্ধারণ করে।
class DepartmentCreate(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=20)
    description: str | None = Field(default=None, max_length=255)
    manager_id: int | None = None
    branch_id: int | None = None
    is_active: bool = True


class DepartmentUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    code: str | None = Field(default=None, min_length=1, max_length=20)
    description: str | None = Field(default=None, max_length=255)
    manager_id: int | None = None
    branch_id: int | None = None
    is_active: bool | None = None


class DepartmentRead(ORMModel):
    id: int
    name: str
    code: str
    description: str | None
    manager_id: int | None
    branch_id: int | None
    is_active: bool
    created_at: datetime | None


class DesignationCreate(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    code: str | None = Field(default=None, max_length=20)
    level: int = Field(default=1, ge=1, le=10)
    department_id: int
    is_active: bool = True


class DesignationUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    code: str | None = Field(default=None, max_length=20)
    level: int | None = Field(default=None, ge=1, le=10)
    department_id: int | None = None
    is_active: bool | None = None


class DesignationRead(ORMModel):
    id: int
    name: str
    code: str | None
    level: int
    department_id: int
    is_active: bool
    created_at: datetime | None


class BranchCreate(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    code: str = Field(min_length=1, max_length=20)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=80)
    country: str = Field(default="Bangladesh", max_length=80)
    timezone: str = Field(default="Asia/Dhaka", max_length=50)
    is_head_office: bool = False
    is_active: bool = True

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("সঠিক টাইমজোন নির্বাচন করুন।") from exc
        return value


class BranchUpdate(ORMModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    code: str | None = Field(default=None, min_length=1, max_length=20)
    address: str | None = Field(default=None, max_length=255)
    city: str | None = Field(default=None, max_length=80)
    country: str | None = Field(default=None, max_length=80)
    timezone: str | None = Field(default=None, max_length=50)
    is_head_office: bool | None = None
    is_active: bool | None = None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except ZoneInfoNotFoundError as exc:
                raise ValueError("সঠিক টাইমজোন নির্বাচন করুন।") from exc
        return value


class BranchRead(ORMModel):
    id: int
    name: str
    code: str
    address: str | None
    city: str | None
    country: str
    timezone: str
    is_head_office: bool
    is_active: bool
    created_at: datetime | None
