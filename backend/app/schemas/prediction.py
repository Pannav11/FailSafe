"""
FAILSAFE Backend — Prediction Schemas
========================================
"""

from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class RiskFactor(BaseModel):
    feature: str
    shap_value: float
    direction: str
    feature_value: Optional[float] = None


class PredictionResponse(BaseModel):
    id: str
    student_id: str
    risk_score: float
    risk_level: str
    shap_values: Optional[Dict[str, float]] = None
    top_risk_factors: Optional[List[RiskFactor]] = None
    predicted_grade: Optional[float] = None
    predicted_g1: Optional[float] = None
    predicted_g2: Optional[float] = None
    predicted_g3: Optional[float] = None
    prediction_stage: Optional[str] = None
    model_version: str
    predicted_at: datetime

    class Config:
        from_attributes = True


class PredictionRunRequest(BaseModel):
    student_ids: Optional[List[str]] = None  # If None, run for all students


class PredictionRunResponse(BaseModel):
    total_predicted: int
    at_risk_count: int
    results: List[PredictionResponse]


class BatchPredictionSummary(BaseModel):
    total_students: int
    predictions_made: int
    risk_distribution: Dict[str, int]
