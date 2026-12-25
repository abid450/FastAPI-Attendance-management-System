# main.py
from fastapi import FastAPI
from sqladmin import Admin, ModelView
from contextlib import asynccontextmanager
from database import engine, AsyncSessionLocal, Base
from auth import router as auth_router
from admin_auth import AdminAuth
from config import settings
from models import User, Employee, Department, Role, Permission, AuditLog # সব মডেল ইমপোর্ট করুন


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
app.include_router(auth_router)

# ✅ SQLAdmin সেটআপ (অথেনটিকেশন সহ)
admin = Admin(
    app,
    session_maker=AsyncSessionLocal, # অ্যাপের সেশন মেকার ব্যবহার করা ভালো
    authentication_backend=AdminAuth(secret_key=settings.SECRET_KEY),
    title="Attendance System Admin",
    base_url="/admin" # ডিফল্টই /admin
)



# admin_views.py (অথবা main.py-তেই)
from sqladmin import ModelView
from models import User, Employee, Department

class UserAdmin(ModelView, model=User):
    name = "User"
    name_plural = "Users"
    icon = "fa-solid fa-user"
    
    # তালিকায় যা দেখাবে
    column_list = [User.id, User.email, User.phone, User.is_active, User.is_verified, User.is_superuser]
    
    # বিস্তারিত পেজে পাসওয়ার্ড হ্যাশ বাদ
    column_details_exclude_list = [User.hashed_password]
    
    # ফর্মে পাসওয়ার্ড হ্যাশ বাদ (কারণ এটি আলাদা লজিক দিয়ে হ্যান্ডেল হয়)
    form_excluded_columns = [User.hashed_password]
    
    # সার্চ ও সর্ট
    column_searchable_list = [User.email, User.first_name, User.last_name]
    column_sortable_list = [User.id, User.email]
    
    # অ্যাকশন
    can_create = False # ইউজার তৈরি সাধারণত রেজিস্ট্রেশন/HR প্যানেল থেকে হবে
    can_edit = True
    can_delete = False # ভুলে ডিলিট হলে বড় ক্ষতি, তাই বন্ধ রাখাই ভালো

class EmployeeAdmin(ModelView, model=Employee):
    name = "Employee"
    name_plural = "Employees"
    column_list = [Employee.id, Employee.employee_code, Employee.first_name, Employee.last_name, Employee.department_id, Employee.status]
    column_searchable_list = [Employee.employee_code, Employee.first_name, Employee.last_name]
    column_sortable_list = [Employee.id, Employee.employee_code]

class DepartmentAdmin(ModelView, model=Department):
    name = "Department"
    name_plural = "Departments"
    column_list = [Department.id, Department.name, Department.code, Department.is_active]
    column_searchable_list = [Department.name, Department.code]

# main.py-তে admin সেটআপের পরে:
admin.add_view(UserAdmin)
admin.add_view(EmployeeAdmin)
admin.add_view(DepartmentAdmin)


