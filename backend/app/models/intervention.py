"""
FAILSAFE Backend — Intervention Model
========================================
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base


class Intervention(Base):
    __tablename__ = "interventions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    prediction_id = Column(String, ForeignKey("predictions.id"), nullable=False)
    student_id = Column(String, ForeignKey("students.id"), nullable=False, index=True)
    type = Column(String, nullable=False)  # extra_classes, counselling, study_plan, etc.
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    priority = Column(String, default="medium")  # critical | high | medium | low
    category = Column(String)  # academic | wellbeing | engagement | family | support
    status = Column(String, default="suggested")  # suggested | applied | completed | dismissed
    triggered_by = Column(String)  # Feature name that triggered this
    applied_by = Column(String, ForeignKey("users.id"), nullable=True)
    suggested_at = Column(DateTime, default=datetime.utcnow)
    applied_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    prediction = relationship("Prediction", back_populates="interventions")
    student = relationship("Student", back_populates="interventions")
    applied_by_user = relationship("User", back_populates="applied_interventions",
                                    foreign_keys=[applied_by])
