"""
FAILSAFE — Intervention Rule Engine
======================================
Auto-generates personalised intervention plans based on SHAP risk factors.
Uses a rule-based approach for transparency and auditability.
"""

from typing import List, Dict, Any


# ─── Intervention Templates ─────────────────────────────────────────────────

INTERVENTION_RULES = {
    # ── Attendance & Engagement ───────────────────────────────────────
    'absences': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val > 6,
        'interventions': [
            {
                'type': 'attendance_monitoring',
                'title': 'Attendance Monitoring Programme',
                'description': (
                    'Student has high absenteeism ({value} absences). '
                    'Enroll in daily attendance monitoring. Set up automated '
                    'alerts if student misses 2+ consecutive days.'
                ),
                'priority': 'high',
                'category': 'engagement'
            },
            {
                'type': 'parent_meeting',
                'title': 'Parent/Guardian Meeting',
                'description': (
                    'Schedule a meeting with parents to discuss attendance '
                    'concerns and identify underlying causes (health, transport, etc.).'
                ),
                'priority': 'medium',
                'category': 'family'
            }
        ]
    },

    # ── Study Habits ─────────────────────────────────────────────────
    'studytime': {
        'condition': lambda shap_val, feat_val: shap_val > 0,
        'interventions': [
            {
                'type': 'study_plan',
                'title': 'Structured Study Plan',
                'description': (
                    'Student reports low weekly study time. Create a personalised '
                    'study schedule with specific goals, time blocks, and check-in points. '
                    'Recommend 2-3 hours of focused study daily.'
                ),
                'priority': 'high',
                'category': 'academic'
            },
            {
                'type': 'peer_tutoring',
                'title': 'Peer Tutoring Assignment',
                'description': (
                    'Pair the student with a high-performing peer for '
                    'weekly study sessions. Peer tutoring improves both '
                    'academic outcomes and social engagement.'
                ),
                'priority': 'medium',
                'category': 'academic'
            }
        ]
    },

    # ── Past Failures ────────────────────────────────────────────────
    'failures': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 1,
        'interventions': [
            {
                'type': 'extra_classes',
                'title': 'Remedial / Extra Classes',
                'description': (
                    'Student has {value} past class failure(s). '
                    'Enroll in after-school remedial sessions focusing on '
                    'core concepts. Schedule 2-3 sessions per week.'
                ),
                'priority': 'high',
                'category': 'academic'
            },
            {
                'type': 'mentor_assignment',
                'title': 'Faculty Mentor Assignment',
                'description': (
                    'Assign a dedicated faculty mentor for weekly 1-on-1 '
                    'check-ins. Mentor to track progress, provide guidance, '
                    'and identify emerging issues early.'
                ),
                'priority': 'high',
                'category': 'support'
            }
        ]
    },

    # ── Alcohol Consumption ──────────────────────────────────────────
    'Dalc': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 3,
        'interventions': [
            {
                'type': 'counselling',
                'title': 'Counselling Referral — Substance Use',
                'description': (
                    'Student reports elevated workday alcohol consumption (level {value}/5). '
                    'Refer to school counsellor for confidential assessment '
                    'and support. Follow institutional safeguarding protocols.'
                ),
                'priority': 'critical',
                'category': 'wellbeing'
            }
        ]
    },

    'Walc': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 3,
        'interventions': [
            {
                'type': 'counselling',
                'title': 'Counselling Referral — Weekend Substance Use',
                'description': (
                    'Student reports elevated weekend alcohol consumption (level {value}/5). '
                    'Refer to school counsellor for wellbeing check-in.'
                ),
                'priority': 'high',
                'category': 'wellbeing'
            }
        ]
    },

    'alcohol_total': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 5,
        'interventions': [
            {
                'type': 'counselling',
                'title': 'Comprehensive Wellbeing Assessment',
                'description': (
                    'Combined alcohol consumption score is high ({value}). '
                    'Arrange a comprehensive wellbeing assessment with the '
                    'school counsellor and consider informing parents/guardians.'
                ),
                'priority': 'critical',
                'category': 'wellbeing'
            }
        ]
    },

    # ── Family & Social ──────────────────────────────────────────────
    'famrel': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val <= 2,
        'interventions': [
            {
                'type': 'counselling',
                'title': 'Pastoral Care / Counselling',
                'description': (
                    'Student reports poor family relationships (level {value}/5). '
                    'Refer to pastoral care team or school counsellor for '
                    'emotional support. Handle with sensitivity and confidentiality.'
                ),
                'priority': 'high',
                'category': 'wellbeing'
            }
        ]
    },

    'parent_edu_avg': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val <= 1.5,
        'interventions': [
            {
                'type': 'family_support',
                'title': 'Family Academic Support Programme',
                'description': (
                    'Student comes from a household with limited parental education. '
                    'Provide additional academic resources, homework help sessions, '
                    'and consider enrolling in school support programmes.'
                ),
                'priority': 'medium',
                'category': 'family'
            }
        ]
    },

    # ── School Support ───────────────────────────────────────────────
    'schoolsup': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val == 0,
        'interventions': [
            {
                'type': 'school_support',
                'title': 'Enroll in School Support Programme',
                'description': (
                    'Student is not currently receiving extra educational support. '
                    'Recommend enrollment in available school support programmes '
                    'for additional academic assistance.'
                ),
                'priority': 'medium',
                'category': 'academic'
            }
        ]
    },

    # ── Lifestyle ────────────────────────────────────────────────────
    'goout': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 4,
        'interventions': [
            {
                'type': 'time_management',
                'title': 'Time Management Workshop',
                'description': (
                    'Student reports high social activity levels. '
                    'Recommend attending a time management workshop to help '
                    'balance social life with academic responsibilities.'
                ),
                'priority': 'low',
                'category': 'skill_building'
            }
        ]
    },

    'freetime': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 4,
        'interventions': [
            {
                'type': 'activity_enrollment',
                'title': 'Structured Extracurricular Activities',
                'description': (
                    'Student has significant unstructured free time. '
                    'Recommend joining academic clubs, sports, or other '
                    'structured activities to build routine and engagement.'
                ),
                'priority': 'low',
                'category': 'engagement'
            }
        ]
    },

    # ── Health ───────────────────────────────────────────────────────
    'health': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val <= 2,
        'interventions': [
            {
                'type': 'health_check',
                'title': 'Health & Wellbeing Check-in',
                'description': (
                    'Student reports poor health status (level {value}/5). '
                    'Coordinate with school nurse/health services for a '
                    'check-up. Consider if health issues affect attendance.'
                ),
                'priority': 'medium',
                'category': 'wellbeing'
            }
        ]
    },

    # ── Age Factor ───────────────────────────────────────────────────
    'age': {
        'condition': lambda shap_val, feat_val: shap_val > 0 and feat_val >= 19,
        'interventions': [
            {
                'type': 'academic_planning',
                'title': 'Academic Recovery Planning',
                'description': (
                    'Student is older than typical cohort (age {value}), '
                    'possibly due to repeated years. Create an accelerated '
                    'recovery plan with clear milestones and deadlines.'
                ),
                'priority': 'medium',
                'category': 'academic'
            }
        ]
    }
}

# ─── Priority ordering ──────────────────────────────────────────────────────
PRIORITY_ORDER = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}


def generate_interventions(
    top_risk_factors: List[Dict[str, Any]],
    student_data: Dict[str, Any] = None,
    max_interventions: int = 5
) -> List[Dict[str, Any]]:
    """
    Generate personalised intervention suggestions based on SHAP risk factors.
    
    Args:
        top_risk_factors: List of dicts with 'feature', 'shap_value', 'direction'
                         (as returned by predict_with_explanation)
        student_data: Optional dict of raw student features for context
        max_interventions: Maximum number of interventions to suggest
    
    Returns:
        List of intervention dicts sorted by priority
    """
    interventions = []
    seen_types = set()  # Avoid duplicate intervention types

    for factor in top_risk_factors:
        feature_name = factor['feature']
        shap_value = factor['shap_value']
        direction = factor.get('direction', 'increases_risk')

        # Only generate interventions for features that INCREASE risk
        if direction != 'increases_risk':
            continue

        # Check if we have rules for this feature
        if feature_name not in INTERVENTION_RULES:
            continue

        rule = INTERVENTION_RULES[feature_name]

        # Get the actual feature value
        feat_value = factor.get('feature_value', 0)
        if student_data and feature_name in student_data:
            feat_value = student_data[feature_name]

        # Check condition
        try:
            if not rule['condition'](shap_value, feat_value):
                continue
        except (TypeError, ValueError):
            continue

        # Add matching interventions
        for intervention_template in rule['interventions']:
            itype = intervention_template['type']
            if itype in seen_types:
                continue

            intervention = {
                'type': itype,
                'title': intervention_template['title'],
                'description': intervention_template['description'].format(
                    value=feat_value
                ),
                'priority': intervention_template['priority'],
                'category': intervention_template['category'],
                'triggered_by': feature_name,
                'shap_value': shap_value,
                'status': 'suggested'
            }
            interventions.append(intervention)
            seen_types.add(itype)

    # Sort by priority
    interventions.sort(key=lambda x: PRIORITY_ORDER.get(x['priority'], 99))

    # Limit to max_interventions
    interventions = interventions[:max_interventions]

    # If no specific interventions matched, provide a generic one
    if not interventions:
        interventions.append({
            'type': 'general_review',
            'title': 'Academic Performance Review',
            'description': (
                'Student has been flagged as at-risk. Schedule a meeting '
                'with the student to discuss their academic progress, '
                'identify challenges, and develop a support plan.'
            ),
            'priority': 'medium',
            'category': 'academic',
            'triggered_by': 'general',
            'shap_value': 0,
            'status': 'suggested'
        })

    return interventions


def generate_intervention_summary(interventions: List[Dict]) -> str:
    """
    Generate a human-readable summary of suggested interventions.
    """
    if not interventions:
        return "No specific interventions suggested at this time."

    lines = ["📋 SUGGESTED INTERVENTIONS", "=" * 40]

    for i, intervention in enumerate(interventions, 1):
        priority_emoji = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢'
        }
        emoji = priority_emoji.get(intervention['priority'], '⚪')

        lines.append(f"\n{emoji} [{intervention['priority'].upper()}] {intervention['title']}")
        lines.append(f"   Category: {intervention['category']}")
        lines.append(f"   Triggered by: {intervention['triggered_by']} "
                     f"(SHAP: {intervention['shap_value']:.4f})")
        lines.append(f"   → {intervention['description']}")

    return '\n'.join(lines)


if __name__ == '__main__':
    # Example usage with mock data
    sample_risk_factors = [
        {
            'feature': 'failures',
            'shap_value': 0.45,
            'direction': 'increases_risk',
            'feature_value': 2
        },
        {
            'feature': 'absences',
            'shap_value': 0.32,
            'direction': 'increases_risk',
            'feature_value': 15
        },
        {
            'feature': 'studytime',
            'shap_value': 0.28,
            'direction': 'increases_risk',
            'feature_value': 1
        },
        {
            'feature': 'Dalc',
            'shap_value': 0.15,
            'direction': 'increases_risk',
            'feature_value': 4
        },
        {
            'feature': 'goout',
            'shap_value': 0.10,
            'direction': 'increases_risk',
            'feature_value': 5
        }
    ]

    interventions = generate_interventions(sample_risk_factors)
    summary = generate_intervention_summary(interventions)
    print(summary)
    print(f"\n✅ Generated {len(interventions)} interventions")
