"""
FAILSAFE Backend — Prediction Model
======================================
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    student_id = Column(String, ForeignKey("students.id"), nullable=False, index=True)
    risk_score = Column(Float, nullable=False)  # 0.0 to 1.0
    risk_level = Column(String, nullable=False)  # low | medium | high | critical
    shap_values = Column(JSON)  # Full SHAP values dict
    top_risk_factors = Column(JSON)  # Top 5-8 factors
    predicted_grade = Column(Float, nullable=True)  # Predicted G3
    predicted_g1 = Column(Float, nullable=True)
    predicted_g2 = Column(Float, nullable=True)
    predicted_g3 = Column(Float, nullable=True)
    prediction_stage = Column(String, default="stage3")  # stage1 | stage2 | stage3
    model_version = Column(String, default="v2.0")
    predicted_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    student = relationship("Student", back_populates="predictions")
    interventions = relationship("Intervention", back_populates="prediction",
                                  cascade="all, delete-orphan")
