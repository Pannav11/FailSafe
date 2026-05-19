"""
FAILSAFE Backend — Student Schemas
=====================================
"""

from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime


class StudentCreate(BaseModel):
    student_id: str
    name: str
    age: Optional[int] = None
    sex: Optional[str] = None
    address: Optional[str] = None
    school: Optional[str] = None
    absences: Optional[int] = 0
    studytime: Optional[int] = None
    failures: Optional[int] = 0
    g1: Optional[float] = None
    raw_features: Optional[Dict[str, Any]] = None


class StudentUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    absences: Optional[int] = None
    studytime: Optional[int] = None
    failures: Optional[int] = None
    g1: Optional[float] = None
    raw_features: Optional[Dict[str, Any]] = None


class StudentResponse(BaseModel):
    id: str
    student_id: str
    name: str
    age: Optional[int]
    sex: Optional[str]
    address: Optional[str]
    school: Optional[str]
    absences: Optional[int]
    studytime: Optional[int]
    failures: Optional[int]
    g1: Optional[float]
    raw_features: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class StudentWithRisk(StudentResponse):
    """Student response with latest prediction data."""
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    top_risk_factor: Optional[str] = None
    predicted_grade: Optional[float] = None
    prediction_stage: Optional[str] = None


class StudentListResponse(BaseModel):
    students: List[StudentWithRisk]
    total: int
    page: int
    per_page: int
