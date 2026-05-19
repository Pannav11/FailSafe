"""
FAILSAFE Backend — Dashboard Routes
======================================
Aggregated analytics for the faculty/HOD dashboard.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.api.v1.deps import get_current_user
from app.services.analytics_service import (
    get_dashboard_overview, get_risk_distribution, get_intervention_stats
)
from app.services.ml_service import get_global_feature_importance

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get dashboard overview statistics."""
    return get_dashboard_overview(db)


@router.get("/risk-distribution")
def risk_distribution(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get student count by risk level."""
    return get_risk_distribution(db)


@router.get("/top-risk-factors")
def top_risk_factors(
    current_user: User = Depends(get_current_user),
):
    """Get global SHAP feature importance ranking."""
    importance = get_global_feature_importance()
    # Return top 15
    top = dict(list(importance.items())[:15])
    return {"factors": top}


@router.get("/intervention-stats")
def intervention_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get intervention application statistics."""
    return get_intervention_stats(db)
