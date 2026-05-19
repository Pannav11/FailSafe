"""
FAILSAFE Backend — Student Model
===================================
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base


class Student(Base):
    __tablename__ = "students"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String, unique=True, index=True, nullable=False)  # External ID
    name = Column(String, nullable=False)
    age = Column(Integer)
    sex = Column(String)
    address = Column(String)
    school = Column(String)
    absences = Column(Integer, default=0)
    studytime = Column(Integer)
    failures = Column(Integer, default=0)
    g1 = Column(Float, nullable=True)  # First period grade (optional)
    raw_features = Column(JSON)  # All 33 raw features stored as JSON
    uploaded_by = Column(String, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    uploaded_by_user = relationship("User", back_populates="students")
    predictions = relationship("Prediction", back_populates="student",
                                order_by="desc(Prediction.predicted_at)",
                                cascade="all, delete-orphan")
    interventions = relationship("Intervention", back_populates="student",
                                  cascade="all, delete-orphan")
