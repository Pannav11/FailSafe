"""
FAILSAFE Backend — Intervention Routes
=========================================
View and manage student interventions.
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.models.student import Student
from app.models.intervention import Intervention
from app.schemas.intervention import (
    InterventionResponse, InterventionStatusUpdate,
    InterventionListResponse, InterventionStats
)
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/interventions", tags=["Interventions"])


@router.get("", response_model=InterventionListResponse)
def list_all_interventions(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all interventions with optional status filter."""
    query = db.query(Intervention)

    if status_filter:
        query = query.filter(Intervention.status == status_filter)

    interventions = query.order_by(Intervention.suggested_at.desc()).all()

    return InterventionListResponse(
        interventions=[InterventionResponse.model_validate(i) for i in interventions],
        total=len(interventions)
    )


@router.get("/stats", response_model=InterventionStats)
def get_intervention_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get intervention statistics."""
    from app.services.analytics_service import get_intervention_stats as _get_stats
    stats = _get_stats(db)
    return InterventionStats(**stats)


@router.get("/student/{student_id}", response_model=InterventionListResponse)
def get_student_interventions(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all interventions for a specific student."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    interventions = (
        db.query(Intervention)
        .filter(Intervention.student_id == student.id)
        .order_by(Intervention.suggested_at.desc())
        .all()
    )

    return InterventionListResponse(
        interventions=[InterventionResponse.model_validate(i) for i in interventions],
        total=len(interventions)
    )


@router.put("/{intervention_id}/apply", response_model=InterventionResponse)
def apply_intervention(
    intervention_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark an intervention as applied."""
    intervention = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=404, detail="Intervention not found")

    intervention.status = "applied"
    intervention.applied_by = current_user.id
    intervention.applied_at = datetime.utcnow()
    db.commit()
    db.refresh(intervention)

    return InterventionResponse.model_validate(intervention)


@router.put("/{intervention_id}/complete", response_model=InterventionResponse)
def complete_intervention(
    intervention_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark an intervention as completed."""
    intervention = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=404, detail="Intervention not found")

    intervention.status = "completed"
    intervention.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(intervention)

    return InterventionResponse.model_validate(intervention)


@router.put("/{intervention_id}/dismiss", response_model=InterventionResponse)
def dismiss_intervention(
    intervention_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Dismiss an intervention suggestion."""
    intervention = db.query(Intervention).filter(Intervention.id == intervention_id).first()
    if not intervention:
        raise HTTPException(status_code=404, detail="Intervention not found")

    intervention.status = "dismissed"
    db.commit()
    db.refresh(intervention)

    return InterventionResponse.model_validate(intervention)
