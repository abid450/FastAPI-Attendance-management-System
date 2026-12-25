# models/employee.py
from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

# কর্মীর পরিচয়, চাকরি ও প্রতিষ্ঠানের সঙ্গে সম্পর্ক সংরক্ষণ করে।
class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # ---- Identity ----
    employee_code = Column(String(20), unique=True, nullable=False, index=True)  # EMP-2025-001
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    phone = Column(String(20), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    gender = Column(String(10), nullable=True)   # male/female/other
    blood_group = Column(String(5), nullable=True)
    address = Column(Text, nullable=True)
    photo_url = Column(String(255), nullable=True)

    # ---- Organization ----
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    designation_id = Column(Integer, ForeignKey("designations.id", ondelete="SET NULL"), nullable=True)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="SET NULL"), nullable=True)
    manager_id = Column(Integer, ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)

    # ---- Employment ----
    employment_type = Column(String(20), default="permanent", nullable=False)  # permanent/contract/intern
    join_date = Column(Date, nullable=False)
    resign_date = Column(Date, nullable=True)
    status = Column(String(20), default="active", nullable=False, index=True)  # active/suspended/resigned/terminated

    # ---- Meta ----
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # ---- Relationships ----
    user = relationship("User", foreign_keys=[user_id], back_populates="employee")
    department = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    designation = relationship("Designation", back_populates="employees")
    branch = relationship("Branch")
    manager = relationship("Employee", remote_side=[id], foreign_keys=[manager_id])
    subordinates = relationship("Employee", foreign_keys=[manager_id], overlaps="manager")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()
