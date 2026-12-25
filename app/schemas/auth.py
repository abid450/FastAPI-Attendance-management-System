import re

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import ORMModel

BD_PHONE_REGEX = re.compile(r"^(?:\+?88|0088)?0?1[3-9]\d{8}$")


# নিবন্ধনের তথ্য ও বাংলাদেশের মোবাইল নম্বর যাচাই করে।
class SignupRequest(ORMModel):
    first_name: str = Field(min_length=2, max_length=80)
    last_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=10, max_length=20)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    confirm_password: str

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        cleaned = re.sub(r"[\s\-()]", "", value.strip())
        if not BD_PHONE_REGEX.fullmatch(cleaned):
            raise ValueError("সঠিক বাংলাদেশি মোবাইল নম্বর লিখুন।")
        digits = re.sub(r"\D", "", cleaned)
        if digits.startswith("0088"):
            digits = digits[4:]
        elif digits.startswith("88"):
            digits = digits[2:]
        return digits

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("দুটি পাসওয়ার্ড মিলছে না।")
        return self


class VerifyOTPRequest(ORMModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")


class ResendOTPRequest(ORMModel):
    email: EmailStr


class RefreshRequest(ORMModel):
    refresh_token: str


class TokenPair(ORMModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRead(ORMModel):
    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None
    role: str
    is_active: bool
    is_verified: bool


class UserMeRead(UserRead):
    roles: list[str] = Field(default_factory=list)
    is_superuser: bool = False
    employee_id: int | None = None
    employee_status: str | None = None


class UserRoleAssignment(ORMModel):
    role_ids: list[int] = Field(min_length=1)


UserOut = UserRead
