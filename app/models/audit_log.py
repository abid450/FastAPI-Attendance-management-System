# models/audit_log.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.sql import func
from database import Base

# গুরুত্বপূর্ণ ব্যবহারকারী ও প্রশাসনিক পরিবর্তনের ইতিহাস সংরক্ষণ করে।
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(50), nullable=False, index=True)      # CREATE, UPDATE, DELETE, LOGIN
    entity = Column(String(50), nullable=False, index=True)      # employee, department, etc.
    entity_id = Column(Integer, nullable=True, index=True)
    changes = Column(JSON, nullable=True)                        # {before: {...}, after: {...}}
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
