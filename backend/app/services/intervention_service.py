"""
FAILSAFE Backend — Intervention Service (3-Checkpoint Tiered)
================================================================
Generates interventions based on risk level at each checkpoint:

  Low risk:    Notification to student and parents
  Medium risk: Meeting with student + notification to parents
  High risk:   Meeting with parent and student

Each intervention includes SHAP-driven reasons explaining
what behavioral factors are causing the risk.
"""

from typing import Dict, Any, List

# ─── Human-readable factor descriptions ─────────────────────────────────────

FACTOR_DESCRIPTIONS = {
    'failures': 'past class failures',
    'absences': 'school absences',
    'studytime': 'weekly study time',
    'goout': 'frequency of going out with friends',
    'Dalc': 'weekday alcohol consumption',
    'Walc': 'weekend alcohol consumption',
    'alcohol_total': 'total alcohol consumption',
    'freetime': 'free time after school',
    'health': 'current health status',
    'famrel': 'quality of family relationships',
    'higher': 'aspiration for higher education',
    'schoolsup': 'extra educational support',
    'famsup': 'family educational support',
    'paid': 'extra paid classes',
    'romantic': 'being in a romantic relationship',
    'internet': 'internet access at home',
    'activities': 'extra-curricular activities',
    'nursery': 'attended nursery school',
    'age': 'student age',
    'Medu': "mother's education level",
    'Fedu': "father's education level",
    'parent_edu_avg': 'average parent education',
    'traveltime': 'home to school travel time',
    'G1': 'first period grade',
    'G2': 'second period grade',
}


def _describe_factor(factor: Dict) -> str:
    """Create human-readable description of a risk factor."""
    name = factor['feature']
    readable = FACTOR_DESCRIPTIONS.get(name, name)
    direction = factor['direction']
    value = factor.get('feature_value', '')

    if direction == 'increases_risk':
        return f"{readable} (value: {value}) is increasing risk"
    else:
        return f"{readable} (value: {value}) is helping reduce risk"


def _get_risk_reasons(top_factors: List[Dict], max_reasons: int = 4) -> List[str]:
    """Extract human-readable risk reasons from SHAP factors."""
    reasons = []
    for f in top_factors[:max_reasons]:
        if f['direction'] == 'increases_risk':
            reasons.append(_describe_factor(f))
    if not reasons and top_factors:
        reasons.append(_describe_factor(top_factors[0]))
    return reasons


def generate_interventions_for_checkpoint(
    checkpoint: int,
    risk_level: str,
    risk_factor: float,
    predicted_grade: float,
    actual_grade: float = None,
    top_factors: List[Dict] = None,
    student_data: Dict = None,
) -> List[Dict]:
    """
    Generate tiered interventions for a checkpoint.

    Returns list of intervention dicts with type, title, description, priority.
    """
    if top_factors is None:
        top_factors = []

    reasons = _get_risk_reasons(top_factors)
    reasons_text = "; ".join(reasons) if reasons else "general academic performance concerns"

    checkpoint_labels = {1: "Before G1 Exam", 2: "Before G2 Exam", 3: "Before G3 Exam"}
    cp_label = checkpoint_labels.get(checkpoint, f"Checkpoint {checkpoint}")

    grade_labels = {1: "G1", 2: "G2", 3: "G3"}
    grade_label = grade_labels.get(checkpoint, "grade")

    interventions = []

    # ─── Deviation info ──────────────────────────────────────────────
    deviation_note = ""
    if actual_grade is not None and checkpoint < 3:
        diff = round(predicted_grade - actual_grade, 1)
        if diff > 0:
            deviation_note = (f" The student scored {actual_grade:.0f} vs the expected "
                            f"{predicted_grade:.0f} (underperformed by {abs(diff):.1f} points).")
        elif diff < 0:
            deviation_note = (f" The student scored {actual_grade:.0f} vs the expected "
                            f"{predicted_grade:.0f} (outperformed by {abs(diff):.1f} points).")

    # ═════════════════════════════════════════════════════════════════
    # LOW RISK — Notification to student and parents
    # ═════════════════════════════════════════════════════════════════
    if risk_level == 'low':
        interventions.append({
            'type': 'notification',
            'title': f'Progress Update — {cp_label}',
            'description': (
                f"Predicted {grade_label}: {predicted_grade:.0f}/20. "
                f"Current risk level is LOW (risk factor: {risk_factor:.0%}).{deviation_note} "
                f"Key factors: {reasons_text}. "
                f"No immediate action required. Continue monitoring."
            ),
            'priority': 'low',
            'category': 'notification',
            'triggered_by': reasons[0] if reasons else 'general assessment',
            'target': 'student_and_parents',
        })

    # ═════════════════════════════════════════════════════════════════
    # MEDIUM RISK — Meeting with student + notification to parents
    # ═════════════════════════════════════════════════════════════════
    elif risk_level == 'medium':
        # Student meeting
        interventions.append({
            'type': 'student_meeting',
            'title': f'Student Meeting Required — {cp_label}',
            'description': (
                f"Predicted {grade_label}: {predicted_grade:.0f}/20. "
                f"Risk level is MEDIUM (risk factor: {risk_factor:.0%}).{deviation_note} "
                f"Schedule a meeting with the student to discuss: {reasons_text}. "
                f"Focus on creating an improvement plan targeting these specific areas."
            ),
            'priority': 'medium',
            'category': 'meeting',
            'triggered_by': reasons[0] if reasons else 'general assessment',
            'target': 'student',
        })
        # Parent notification
        interventions.append({
            'type': 'parent_notification',
            'title': f'Parent Notification — {cp_label}',
            'description': (
                f"Your child's predicted {grade_label} is {predicted_grade:.0f}/20, indicating "
                f"moderate academic risk.{deviation_note} "
                f"Key concerns: {reasons_text}. "
                f"A meeting has been scheduled with your child to discuss an improvement plan. "
                f"Your support at home would be valuable."
            ),
            'priority': 'medium',
            'category': 'notification',
            'triggered_by': reasons[0] if reasons else 'general assessment',
            'target': 'parents',
        })

    # ═════════════════════════════════════════════════════════════════
    # HIGH RISK — Meeting with parent AND student
    # ═════════════════════════════════════════════════════════════════
    elif risk_level in ('high', 'critical'):
        priority_label = 'CRITICAL' if risk_level == 'critical' else 'HIGH'
        interventions.append({
            'type': 'parent_student_meeting',
            'title': f'{"🚨 CRITICAL" if risk_level == "critical" else "Urgent"}: Parent-Student Meeting — {cp_label}',
            'description': (
                f"Predicted {grade_label}: {predicted_grade:.0f}/20. "
                f"Risk level is {priority_label} (risk factor: {risk_factor:.0%}).{deviation_note} "
                f"An urgent joint meeting with both the student and parents is required. "
                f"Critical factors to discuss: {reasons_text}. "
                f"Immediate intervention is needed to prevent academic failure."
            ),
            'priority': 'critical' if risk_level == 'critical' else 'high',
            'category': 'meeting',
            'triggered_by': reasons[0] if reasons else 'general assessment',
            'target': 'student_and_parents',
        })

        # Also add specific action items based on top risk factors
        for factor in top_factors[:3 if risk_level == 'critical' else 2]:
            if factor['direction'] == 'increases_risk':
                action = _get_action_for_factor(factor['feature'], factor.get('feature_value'))
                if action:
                    interventions.append({
                        'type': 'action_plan',
                        'title': action['title'],
                        'description': action['description'],
                        'priority': 'critical' if risk_level == 'critical' else 'high',
                        'category': 'support',
                        'triggered_by': factor['feature'],
                        'target': action.get('target', 'student'),
                    })

    return interventions


def _get_action_for_factor(feature: str, value=None) -> Dict:
    """Generate specific action item for a risk factor."""
    actions = {
        'failures': {
            'title': 'Academic Recovery Program',
            'description': 'Enroll student in tutoring and additional academic support sessions to address past failures.',
            'target': 'student',
        },
        'absences': {
            'title': 'Attendance Improvement Plan',
            'description': f'Student has {int(value) if value else "high"} absences. Implement attendance tracking and address root causes of absenteeism.',
            'target': 'student_and_parents',
        },
        'studytime': {
            'title': 'Study Skills Workshop',
            'description': 'Enroll student in study skills program to improve study habits and time management.',
            'target': 'student',
        },
        'Dalc': {
            'title': 'Wellness Counseling Referral',
            'description': 'Refer student for counseling regarding weekday alcohol consumption patterns.',
            'target': 'student_and_parents',
        },
        'Walc': {
            'title': 'Wellness Counseling Referral',
            'description': 'Refer student for counseling regarding weekend alcohol consumption patterns.',
            'target': 'student_and_parents',
        },
        'alcohol_total': {
            'title': 'Wellness Counseling Referral',
            'description': 'Refer student for counseling regarding alcohol consumption patterns.',
            'target': 'student_and_parents',
        },
        'goout': {
            'title': 'Time Management Coaching',
            'description': 'Help student balance social activities with academics through structured scheduling.',
            'target': 'student',
        },
        'freetime': {
            'title': 'Structured After-School Program',
            'description': 'Recommend structured activities to help student use free time more productively.',
            'target': 'student',
        },
        'schoolsup': {
            'title': 'Additional Academic Support',
            'description': 'Ensure student is receiving adequate school-provided educational support.',
            'target': 'student',
        },
        'famsup': {
            'title': 'Family Engagement Program',
            'description': 'Connect family with resources to provide better educational support at home.',
            'target': 'parents',
        },
    }
    return actions.get(feature)


def generate_interventions_for_student(
    top_risk_factors: List[Dict],
    student_data: Dict = None,
    checkpoints: List[Dict] = None,
    active_checkpoint: int = 3,
) -> List[Dict]:
    """
    Generate interventions based on the active checkpoint.
    Called from predictions route.
    """
    if checkpoints:
        active = checkpoints[active_checkpoint - 1]
        return generate_interventions_for_checkpoint(
            checkpoint=active_checkpoint,
            risk_level=active['risk_level'],
            risk_factor=active['risk_factor'],
            predicted_grade=active['predicted_grade'],
            actual_grade=active.get('actual_grade'),
            top_factors=active['top_factors'],
            student_data=student_data,
        )
    else:
        # Fallback: use top_risk_factors directly
        return generate_interventions_for_checkpoint(
            checkpoint=active_checkpoint,
            risk_level='medium',
            risk_factor=0.5,
            predicted_grade=10.0,
            top_factors=top_risk_factors,
            student_data=student_data,
        )
