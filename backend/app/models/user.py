"""
FAILSAFE Backend — User Model
================================
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="faculty", nullable=False)  # faculty | hod | admin
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    students = relationship("Student", back_populates="uploaded_by_user")
    applied_interventions = relationship("Intervention", back_populates="applied_by_user",
                                         foreign_keys="Intervention.applied_by")
