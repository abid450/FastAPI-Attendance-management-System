from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqladmin import Admin

from app.admin.authentication import AdminAuth
from app.admin.views import (
    AttendanceAdmin, AuditLogAdmin, BranchAdmin, DepartmentAdmin,
    DesignationAdmin, EmployeeAdmin, PermissionAdmin, RoleAdmin, UserAdmin,
)
from app.api.v1.router import api_router
from config import settings
from database import engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await engine.dispose()


# Frontend-এর স্থানীয় পোর্ট ও অনুমোদিত সাইট থেকে API অনুরোধ গ্রহণ করে।
app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router, prefix="/api/v1")


# ইনপুট যাচাইয়ের স্বয়ংক্রিয় ইংরেজি বার্তা বাংলায় রূপান্তর করে।
@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request, exc: RequestValidationError):
    messages = {
        "missing": "এই তথ্যটি দিতে হবে।",
        "string_too_short": "লেখাটি আরও বড় হতে হবে।",
        "string_too_long": "লেখাটি নির্ধারিত সীমার চেয়ে বড় হয়েছে।",
        "string_pattern_mismatch": "লেখাটির ফরম্যাট সঠিক নয়।",
        "email": "সঠিক ইমেইল ঠিকানা লিখুন।",
        "int_parsing": "এখানে পূর্ণসংখ্যা লিখুন।",
        "int_type": "এখানে পূর্ণসংখ্যা দিতে হবে।",
        "greater_than_equal": "দেওয়া মানটি সর্বনিম্ন সীমার চেয়ে কম।",
        "less_than_equal": "দেওয়া মানটি সর্বোচ্চ সীমার চেয়ে বেশি।",
        "bool_parsing": "এখানে হ্যাঁ অথবা না নির্বাচন করুন।",
        "literal_error": "তালিকা থেকে একটি বৈধ মান নির্বাচন করুন।",
        "date_from_datetime_parsing": "সঠিক তারিখ লিখুন।",
        "datetime_parsing": "সঠিক তারিখ ও সময় লিখুন।",
        "list_type": "তথ্যগুলো তালিকা আকারে দিতে হবে।",
        "value_error": "দেওয়া তথ্যটি সঠিক নয়।",
    }
    field_names = {
        "email": "ইমেইল", "password": "পাসওয়ার্ড", "confirm_password": "পাসওয়ার্ড নিশ্চিতকরণ",
        "phone": "ফোন নম্বর", "first_name": "নামের প্রথম অংশ", "last_name": "নামের শেষ অংশ",
        "otp": "OTP", "start_date": "শুরুর তারিখ", "end_date": "শেষ তারিখ",
        "timezone": "টাইমজোন", "employee_code": "কর্মী কোড", "permission_ids": "অনুমতি",
        "role_ids": "ভূমিকা", "name": "নাম", "code": "কোড", "description": "বিবরণ",
        "manager_id": "ব্যবস্থাপক", "branch_id": "শাখা", "department_id": "বিভাগ",
        "designation_id": "পদবি", "address": "ঠিকানা", "city": "শহর", "country": "দেশ",
        "level": "স্তর", "status": "অবস্থা", "gender": "লিঙ্গ", "blood_group": "রক্তের গ্রুপ",
        "join_date": "যোগদানের তারিখ", "resign_date": "চাকরি ছাড়ার তারিখ", "limit": "সীমা",
        "offset": "শুরুর অবস্থান", "display_name": "প্রদর্শিত নাম", "action": "কাজ",
        "module": "মডিউল", "is_active": "সক্রিয় অবস্থা", "is_verified": "যাচাইকরণ অবস্থা",
    }
    details = []
    for error in exc.errors():
        location = error.get("loc", ())
        field = field_names.get(str(location[-1]), "তথ্য") if location else "তথ্য"
        message = error.get("msg", "")
        if error.get("type") == "string_too_short":
            minimum = error.get("ctx", {}).get("min_length")
            message = f"কমপক্ষে {minimum} অক্ষর লিখুন।" if minimum else messages["string_too_short"]
        elif error.get("type") == "string_too_long":
            maximum = error.get("ctx", {}).get("max_length")
            message = f"সর্বোচ্চ {maximum} অক্ষর লিখুন।" if maximum else messages["string_too_long"]
        elif error.get("type") == "greater_than_equal":
            minimum = error.get("ctx", {}).get("ge")
            message = f"{minimum} বা তার বেশি মান দিন।" if minimum is not None else messages["greater_than_equal"]
        elif error.get("type") == "less_than_equal":
            maximum = error.get("ctx", {}).get("le")
            message = f"{maximum} বা তার কম মান দিন।" if maximum is not None else messages["less_than_equal"]
        elif error.get("type") == "value_error":
            # Validator-এর বাংলা নির্দিষ্ট বার্তাটি অপরিবর্তিত রাখে।
            original = error.get("msg", "").removeprefix("Value error, ").strip()
            message = original if any("\u0980" <= char <= "\u09ff" for char in original) else messages["value_error"]
        else:
            message = messages.get(error.get("type"), messages["value_error"])
        details.append(f"{field}: {message}")
    return JSONResponse(status_code=422, content={"detail": " ".join(details)})


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok"}


admin = Admin(
    app,
    engine,
    authentication_backend=AdminAuth(secret_key=settings.SECRET_KEY),
    title=f"{settings.APP_NAME} Admin",
)
for view in (
    UserAdmin, EmployeeAdmin, DepartmentAdmin, DesignationAdmin, BranchAdmin,
    RoleAdmin, PermissionAdmin, AttendanceAdmin, AuditLogAdmin,
):
    admin.add_view(view)
