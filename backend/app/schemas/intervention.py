"""
FAILSAFE Backend — Intervention Schemas
==========================================
"""

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class InterventionResponse(BaseModel):
    id: str
    prediction_id: str
    student_id: str
    type: str
    title: str
    description: str
    priority: str
    category: Optional[str]
    status: str
    triggered_by: Optional[str]
    suggested_at: datetime
    applied_at: Optional[datetime]
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class InterventionStatusUpdate(BaseModel):
    status: str  # applied | completed | dismissed


class InterventionListResponse(BaseModel):
    interventions: List[InterventionResponse]
    total: int


class InterventionStats(BaseModel):
    total_suggested: int
    total_applied: int
    total_completed: int
    total_dismissed: int
    application_rate: float
