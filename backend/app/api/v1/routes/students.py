"""
FAILSAFE Backend — Student Routes
====================================
Student CRUD operations and CSV bulk upload.
"""

import io
import csv
import uuid
import hashlib
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.models.student import Student
from app.models.prediction import Prediction
from app.schemas.student import (
    StudentCreate, StudentUpdate, StudentResponse,
    StudentWithRisk, StudentListResponse
)
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/students", tags=["Students"])


def _generate_student_fingerprint(row: dict) -> str:
    """
    Create a deterministic student ID from row data.
    Uses key fields to create a unique hash so re-uploading
    the same CSV correctly detects duplicates.
    """
    # Use all identifying fields to create fingerprint
    fingerprint_fields = [
        str(row.get('school', '')),
        str(row.get('sex', '')),
        str(row.get('age', '')),
        str(row.get('address', '')),
        str(row.get('famsize', '')),
        str(row.get('Pstatus', '')),
        str(row.get('Medu', '')),
        str(row.get('Fedu', '')),
        str(row.get('Mjob', '')),
        str(row.get('Fjob', '')),
        str(row.get('reason', '')),
        str(row.get('guardian', '')),
        str(row.get('traveltime', '')),
        str(row.get('studytime', '')),
        str(row.get('failures', '')),
        str(row.get('absences', '')),
        str(row.get('G1', '')),
        str(row.get('G2', '')),
        str(row.get('G3', '')),
    ]
    fingerprint = '|'.join(fingerprint_fields)
    hash_hex = hashlib.sha256(fingerprint.encode()).hexdigest()[:8].upper()
    return f"STU-{hash_hex}"


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Bulk upload students from a CSV file.
    Expected format matches UCI Student Performance dataset columns.
    Duplicates are detected by a hash of the student's data fields.
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    content = await file.read()
    text = content.decode('utf-8')

    # Auto-detect delimiter (UCI dataset uses semicolons, standard CSVs use commas)
    try:
        sample = text[:2000]
        dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
        reader = csv.DictReader(io.StringIO(text), delimiter=dialect.delimiter)
    except csv.Error:
        reader = csv.DictReader(io.StringIO(text))

    created = 0
    skipped = 0
    errors = []

    for i, row in enumerate(reader):
        try:
            # Use explicit student_id if present, otherwise generate from data fingerprint
            if row.get('student_id'):
                sid = row['student_id']
            else:
                sid = _generate_student_fingerprint(row)

            name = row.get('name', f"Student {sid}")

            # Check for duplicate by student_id (deterministic hash)
            existing = db.query(Student).filter(Student.student_id == sid).first()
            if existing:
                skipped += 1
                continue

            # Extract key fields
            student = Student(
                student_id=sid,
                name=name,
                age=int(row.get('age', 0)) if row.get('age') else None,
                sex=row.get('sex', ''),
                address=row.get('address', ''),
                school=row.get('school', ''),
                absences=int(row.get('absences', 0)) if row.get('absences') else 0,
                studytime=int(row.get('studytime', 0)) if row.get('studytime') else None,
                failures=int(row.get('failures', 0)) if row.get('failures') else 0,
                g1=float(row.get('G1', 0)) if row.get('G1') else None,
                raw_features=dict(row),  # Store all columns as JSON
                uploaded_by=current_user.id
            )
            db.add(student)
            created += 1

        except Exception as e:
            db.rollback()
            errors.append(f"Row {i+1}: {str(e)}")

    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database commit failed: {str(e)}")

    return {
        "message": f"Upload complete",
        "created": created,
        "skipped": skipped,
        "errors": errors[:10]  # Limit error messages
    }

@router.delete("/clear-all")
def clear_all_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Clear ALL student data, predictions, and interventions.
    This is a destructive operation — use with caution.
    """
    from app.models.intervention import Intervention
    from app.models.prediction import Prediction

    # Delete in order: interventions → predictions → students
    intv_count = db.query(Intervention).delete()
    pred_count = db.query(Prediction).delete()
    student_count = db.query(Student).delete()
    db.commit()

    return {
        "message": "All data cleared",
        "students_deleted": student_count,
        "predictions_deleted": pred_count,
        "interventions_deleted": intv_count,
    }


@router.get("", response_model=StudentListResponse)
def list_students(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    risk_level: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all students with optional risk level filter and search."""
    query = db.query(Student)

    # Search by name or student_id
    if search:
        query = query.filter(
            (Student.name.ilike(f"%{search}%")) |
            (Student.student_id.ilike(f"%{search}%"))
        )

    total = query.count()

    # Pagination
    students = query.offset((page - 1) * per_page).limit(per_page).all()

    # Attach latest risk info
    results = []
    for s in students:
        latest_pred = (
            db.query(Prediction)
            .filter(Prediction.student_id == s.id)
            .order_by(Prediction.predicted_at.desc())
            .first()
        )

        student_data = StudentWithRisk.model_validate(s)
        if latest_pred:
            student_data.risk_score = latest_pred.risk_score
            student_data.risk_level = latest_pred.risk_level
            student_data.predicted_grade = latest_pred.predicted_g3 or latest_pred.predicted_grade
            student_data.prediction_stage = latest_pred.prediction_stage
            if latest_pred.top_risk_factors:
                factors = latest_pred.top_risk_factors
                if isinstance(factors, list) and len(factors) > 0:
                    student_data.top_risk_factor = factors[0].get('feature', '')

        results.append(student_data)

    # Filter by risk level (after enrichment)
    if risk_level:
        results = [r for r in results if r.risk_level == risk_level]
        total = len(results)

    return StudentListResponse(
        students=results,
        total=total,
        page=page,
        per_page=per_page
    )


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a single student by ID."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    return StudentResponse.model_validate(student)


@router.put("/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: str,
    update_data: StudentUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update student data."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    update_dict = update_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)
    return StudentResponse.model_validate(student)


@router.delete("/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(
    student_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a student."""
    student = db.query(Student).filter(
        (Student.id == student_id) | (Student.student_id == student_id)
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    db.delete(student)
    db.commit()
