"""
FAILSAFE Backend — Analytics Service
=======================================
Aggregated dashboard analytics queries.
"""

from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any
from app.models.student import Student
from app.models.prediction import Prediction
from app.models.intervention import Intervention


def get_dashboard_overview(db: Session) -> Dict[str, Any]:
    """Get overview stats for the dashboard."""
    total_students = db.query(func.count(Student.id)).scalar() or 0

    # Get latest prediction per student using subquery
    from sqlalchemy import desc
    latest_predictions = (
        db.query(Prediction)
        .order_by(desc(Prediction.predicted_at))
        .all()
    )

    # Deduplicate: keep only latest per student
    seen = set()
    unique_predictions = []
    for p in latest_predictions:
        if p.student_id not in seen:
            seen.add(p.student_id)
            unique_predictions.append(p)

    at_risk_count = sum(1 for p in unique_predictions if p.risk_score >= 0.3)
    high_risk_count = sum(1 for p in unique_predictions if p.risk_level in ('high', 'critical'))

    # Intervention stats
    total_interventions = db.query(func.count(Intervention.id)).scalar() or 0
    applied_interventions = db.query(func.count(Intervention.id)).filter(
        Intervention.status.in_(['applied', 'completed'])
    ).scalar() or 0

    return {
        'total_students': total_students,
        'at_risk_count': at_risk_count,
        'high_risk_count': high_risk_count,
        'high_risk_percentage': round((high_risk_count / total_students * 100) if total_students > 0 else 0, 1),
        'total_interventions': total_interventions,
        'applied_interventions': applied_interventions,
        'students_predicted': len(unique_predictions)
    }


def get_risk_distribution(db: Session) -> Dict[str, int]:
    """Count students by risk level from latest predictions."""
    predictions = db.query(Prediction).order_by(Prediction.predicted_at.desc()).all()

    seen = set()
    distribution = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}

    for p in predictions:
        if p.student_id not in seen:
            seen.add(p.student_id)
            level = p.risk_level or 'low'
            if level in distribution:
                distribution[level] += 1

    return distribution


def get_intervention_stats(db: Session) -> Dict[str, Any]:
    """Intervention statistics."""
    total = db.query(func.count(Intervention.id)).scalar() or 0
    applied = db.query(func.count(Intervention.id)).filter(
        Intervention.status == 'applied'
    ).scalar() or 0
    completed = db.query(func.count(Intervention.id)).filter(
        Intervention.status == 'completed'
    ).scalar() or 0
    dismissed = db.query(func.count(Intervention.id)).filter(
        Intervention.status == 'dismissed'
    ).scalar() or 0

    return {
        'total_suggested': total,
        'total_applied': applied,
        'total_completed': completed,
        'total_dismissed': dismissed,
        'application_rate': round(((applied + completed) / total * 100) if total > 0 else 0, 1)
    }
