# models/designation.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

# বিভাগের পদবি ও তার স্তর সংরক্ষণ করে।
class Designation(Base):
    __tablename__ = "designations"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, index=True)
    code = Column(String(20), nullable=True, index=True)
    level = Column(Integer, default=1, nullable=False)   # 1=junior, 5=senior
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    department = relationship("Department", back_populates="designations")
    employees = relationship("Employee", back_populates="designation")

    __table_args__ = (
        # একই ডিপার্টমেন্টে একই নামের designation থাকতে পারবে না
        __import__("sqlalchemy").UniqueConstraint("name", "department_id", name="uq_designation_name_dept"),
    )
