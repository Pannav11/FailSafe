"""
FAILSAFE Backend — Prediction Routes
=======================================
Run ML predictions, get results, and view history.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from app.db.session import get_db
from app.models.user import User
from app.models.student import Student
from app.models.prediction import Prediction
from app.models.intervention import Intervention
from app.schemas.prediction import PredictionResponse, PredictionRunRequest, BatchPredictionSummary
from app.api.v1.deps import get_current_user
from app.services.ml_service import predict_student
from app.services.intervention_service import generate_interventions_for_student

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.post("/run", response_model=BatchPredictionSummary)
def run_predictions(
    request: Optional[PredictionRunRequest] = Body(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Run ML predictions for students.
    If student_ids provided, predict for those only. Otherwise predict for all.
    """
    if request and request.student_ids:
        students = db.query(Student).filter(
            Student.student_id.in_(request.student_ids) |
            Student.id.in_(request.student_ids)
        ).all()
    else:
        students = db.query(Student).all()

    if not students:
        raise HTTPException(status_code=404, detail="No students found")

    risk_distribution = {'low': 0, 'medium': 0, 'high': 0, 'critical': 0}
    predictions_made = 0

    for student in students:
        if not student.raw_features:
            continue

        try:
            # Run prediction
            result = predict_student(student.raw_features)

            # Save prediction to DB
            prediction = Prediction(
                student_id=student.id,
                risk_score=result['risk_score'],
                risk_level=result['risk_level'],
                shap_values=result['shap_values'],
                top_risk_factors=result['top_risk_factors'],
                predicted_grade=result.get('predicted_g3'),
                predicted_g1=result.get('predicted_g1'),
                predicted_g2=result.get('predicted_g2'),
                predicted_g3=result.get('predicted_g3'),
                prediction_stage=result.get('prediction_stage', 'stage3'),
                model_version="v2.0",
                predicted_at=datetime.utcnow()
            )
            db.add(prediction)
            db.flush()  # Get prediction ID

            # Generate interventions if at-risk
            if result['at_risk']:
                interventions = generate_interventions_for_student(
                    top_risk_factors=result['top_risk_factors'],
                    student_data=student.raw_features,
                    checkpoints=result.get('checkpoints'),
                    active_checkpoint=result.get('active_checkpoint', 3),
                )
                for intv in interventions:
                    intervention = Intervention(
                        prediction_id=prediction.id,
                        student_id=student.id,
                        type=intv['type'],
                        title=intv['title'],
                        description=intv['description'],
                        priority=intv['priority'],
                        category=intv.get('category', ''),
                        triggered_by=intv.get('triggered_by', ''),
                        status='suggested'
                    )
                    db.add(intervention)

            level = result['risk_level']
            if level in risk_distribution:
                risk_distribution[level] += 1
            predictions_made += 1

        except Exception as e:
            print(f"[WARN] Prediction failed for student {student.student_id}: {e}")
            continue

    db.commit()

    return BatchPredictionSummary(
        total_students=len(students),
        predictions_made=predictions_made,
        risk_distribution=risk_distribution
    )


@router.get("/{student_id}", response_model=PredictionResponse)
def get_latest_prediction(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the latest prediction for a student."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    prediction = (
        db.query(Prediction)
        .filter(Prediction.student_id == student.id)
        .order_by(Prediction.predicted_at.desc())
        .first()
    )

    if not prediction:
        raise HTTPException(status_code=404, detail="No prediction found for this student")

    return PredictionResponse.model_validate(prediction)


@router.get("/{student_id}/history", response_model=List[PredictionResponse])
def get_prediction_history(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get prediction history for a student over time."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    predictions = (
        db.query(Prediction)
        .filter(Prediction.student_id == student.id)
        .order_by(Prediction.predicted_at.desc())
        .all()
    )

    return [PredictionResponse.model_validate(p) for p in predictions]
