# models/branch.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from database import Base

# অফিস শাখার ঠিকানা ও স্থানীয় টাইমজোন সংরক্ষণ করে।
class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, index=True)
    code = Column(String(20), nullable=False, unique=True, index=True)
    address = Column(String(255), nullable=True)
    city = Column(String(80), nullable=True)
    country = Column(String(80), default="Bangladesh", nullable=False)
    timezone = Column(String(50), default="Asia/Dhaka", nullable=False)
    is_head_office = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
