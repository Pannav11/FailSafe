"""
FAILSAFE Backend — ML Service (3-Checkpoint Risk System)
==============================================================
3 checkpoints across the semester:

Checkpoint 1 (Before G1): Predict G1 from behavior → initial risk factor
Checkpoint 2 (Before G2): Compare predicted G1 vs actual G1 → recalculate risk
Checkpoint 3 (Before G3): Predict G3 from behavior + G1 + G2 → final risk

Risk Factor Calculation:
  - Based on predicted grade vs passing threshold (10/20)
  - Adjusted by deviation between predicted and actual grades
  - SHAP explains what behavioral factors drive the risk

Interventions:
  Low:    Notification to student and parents
  Medium: Meeting with student + notification to parents
  High:   Meeting with parent and student
"""

import os
import sys
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional

from app.core.config import settings

sys.path.insert(0, os.path.abspath(settings.ML_SRC_PATH))

# ─── Globals ────────────────────────────────────────────────────────────────
_models = {}
_scalers = {}
_features = {}
_encoders = None
_explainers = {}  # SHAP explainer for each stage

RISK_THRESHOLD = 10  # G3 < 10 → at-risk
GRADE_MAX = 20

# Feature lists matching preprocess.py
BINARY_FEATURES = [
    'schoolsup', 'famsup', 'paid', 'activities',
    'nursery', 'higher', 'internet', 'romantic'
]

CATEGORICAL_FEATURES = ['school', 'sex', 'address', 'famsize', 'Pstatus',
                        'Mjob', 'Fjob', 'reason', 'guardian']

NUMERIC_FEATURES_BASE = [
    'age', 'Medu', 'Fedu', 'traveltime', 'studytime', 'failures',
    'famrel', 'freetime', 'goout', 'Dalc', 'Walc', 'health', 'absences'
]

DERIVED_FEATURES = ['parent_edu_avg', 'alcohol_total']


def load_model():
    """Load all 3 stage model artifacts at startup."""
    global _models, _scalers, _features, _encoders, _explainers

    model_dir = os.path.abspath(settings.ML_MODEL_PATH)
    print(f"[ML] Loading cascading models from {model_dir}")

    try:
        _encoders = joblib.load(os.path.join(model_dir, 'encoders.pkl'))
        import shap

        for stage in [1, 2, 3]:
            _models[stage] = joblib.load(os.path.join(model_dir, f'stage{stage}_model.pkl'))
            _scalers[stage] = joblib.load(os.path.join(model_dir, f'scaler_stage{stage}.pkl'))
            _features[stage] = joblib.load(os.path.join(model_dir, f'feature_names_stage{stage}.pkl'))
            _explainers[stage] = shap.TreeExplainer(_models[stage])
            print(f"[ML] Stage {stage} loaded: {len(_features[stage])} features")

        print(f"[ML] ✅ All 3 stage models loaded successfully")
        return True
    except Exception as e:
        print(f"[ML] Error loading models: {e}")
        return False


def _safe_float(val, default=0.0):
    if val is None or val == '' or val == 'NA':
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def _has_grade(raw_features, grade_key):
    val = raw_features.get(grade_key)
    if val is None or val == '' or val == 'NA':
        return False
    try:
        float(val)
        return True
    except (ValueError, TypeError):
        return False


def _preprocess_for_stage(raw_features, stage, g1_val=None, g2_val=None):
    """Preprocess raw features for a specific stage model."""
    converted = {}
    all_numeric = NUMERIC_FEATURES_BASE + ['G1', 'G2', 'G3']
    for k, v in raw_features.items():
        if k in all_numeric:
            converted[k] = _safe_float(v)
        else:
            converted[k] = v

    if g1_val is not None:
        converted['G1'] = g1_val
    if g2_val is not None:
        converted['G2'] = g2_val

    df = pd.DataFrame([converted])

    # Encode binary features
    for col in BINARY_FEATURES:
        if col in df.columns and _encoders and col in _encoders:
            try:
                df[col] = _encoders[col].transform(df[col])
            except (ValueError, KeyError):
                df[col] = df[col].map({'yes': 1, 'no': 0}).fillna(0).astype(int)

    # Derived features
    if 'Medu' in df.columns and 'Fedu' in df.columns:
        df['parent_edu_avg'] = (df['Medu'].astype(float) + df['Fedu'].astype(float)) / 2.0
    if 'Dalc' in df.columns and 'Walc' in df.columns:
        df['alcohol_total'] = df['Dalc'].astype(float) + df['Walc'].astype(float)

    # One-hot encode
    cat_cols = [c for c in CATEGORICAL_FEATURES if c in df.columns]
    if cat_cols:
        df = pd.get_dummies(df, columns=cat_cols, drop_first=True)

    # Drop columns not needed for this stage
    if stage == 1:
        drop = ['G1', 'G2', 'G3', 'at_risk', 'risk_level', 'subject']
    elif stage == 2:
        drop = ['G2', 'G3', 'at_risk', 'risk_level', 'subject']
    else:
        drop = ['G3', 'at_risk', 'risk_level', 'subject']
    for col in drop:
        if col in df.columns:
            df = df.drop(columns=[col])

    # Align with training features
    feature_names = _features[stage]
    for col in feature_names:
        if col not in df.columns:
            df[col] = 0
    df = df[feature_names]

    # Ensure numeric
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

    # Scale
    grade_cols = []
    if stage >= 2:
        grade_cols.append('G1')
    if stage >= 3:
        grade_cols.append('G2')
    numeric_cols = [c for c in NUMERIC_FEATURES_BASE + DERIVED_FEATURES + grade_cols if c in df.columns]
    df[numeric_cols] = _scalers[stage].transform(df[numeric_cols])

    return df


def _get_shap_explanation(X, stage):
    """Get SHAP explanation for a prediction at a given stage."""
    explainer = _explainers[stage]
    shap_values = explainer.shap_values(X)

    if isinstance(shap_values, list):
        sv = shap_values[0]
    else:
        sv = shap_values[0] if len(shap_values.shape) > 1 else shap_values

    base_value = explainer.expected_value
    if isinstance(base_value, (list, np.ndarray)):
        base_value = float(base_value[0])

    feature_names = _features[stage]
    shap_dict = {feature_names[i]: round(float(sv[i]), 4) for i in range(len(feature_names))}

    return shap_dict, float(base_value)


def _compute_risk_factor(predicted_grade, actual_grade=None):
    """
    Compute risk factor (0.0 to 1.0):
      - Based on how far below the threshold the predicted grade is
      - If actual grade available, incorporate deviation
    """
    # Base risk from predicted grade
    base_risk = max(0.0, (RISK_THRESHOLD - predicted_grade) / RISK_THRESHOLD)

    if actual_grade is not None:
        # Deviation: if actual < predicted → student performing worse → risk increases
        deviation = predicted_grade - actual_grade
        deviation_factor = deviation / GRADE_MAX  # normalized
        # Blend: 60% from predicted, 40% from deviation
        risk = 0.6 * base_risk + 0.4 * max(0, deviation_factor + base_risk)
    else:
        risk = base_risk

    return round(max(0.0, min(1.0, risk)), 4)


def _get_risk_level(risk_factor):
    """Map risk factor to level."""
    if risk_factor >= 0.5:
        return 'critical'
    elif risk_factor >= 0.35:
        return 'high'
    elif risk_factor >= 0.15:
        return 'medium'
    else:
        return 'low'


def _build_top_factors(shap_dict, raw_features, X, stage):
    """Build top risk factor list from SHAP values."""
    sorted_factors = sorted(shap_dict.items(), key=lambda x: abs(x[1]), reverse=True)
    top_factors = []
    for name, value in sorted_factors[:8]:
        raw_val = raw_features.get(name, 0)
        try:
            raw_val = float(raw_val)
        except (ValueError, TypeError):
            raw_val = float(X[name].values[0]) if name in X.columns else 0.0

        # For regression: negative SHAP = lowers predicted grade = increases risk
        top_factors.append({
            'feature': name,
            'shap_value': round(value, 4),
            'direction': 'increases_risk' if value < 0 else 'decreases_risk',
            'feature_value': raw_val
        })
    return top_factors


def predict_student(raw_features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run 3-checkpoint prediction for a student.
    Returns all checkpoint results based on available data.
    """
    if not _models:
        load_model()

    has_g1 = _has_grade(raw_features, 'G1')
    has_g2 = _has_grade(raw_features, 'G2')

    actual_g1 = _safe_float(raw_features.get('G1')) if has_g1 else None
    actual_g2 = _safe_float(raw_features.get('G2')) if has_g2 else None

    checkpoints = []

    # ═══════════════════════════════════════════════════════════════════
    # CHECKPOINT 1: Before G1 — Predict G1 from behavior only
    # ═══════════════════════════════════════════════════════════════════
    X1 = _preprocess_for_stage(raw_features, 1)
    predicted_g1 = float(_models[1].predict(X1)[0])
    predicted_g1 = max(0, min(20, round(predicted_g1, 1)))

    # Risk factor at checkpoint 1
    cp1_risk = _compute_risk_factor(predicted_g1)
    cp1_level = _get_risk_level(cp1_risk)

    # SHAP for checkpoint 1
    shap_dict_1, base_1 = _get_shap_explanation(X1, 1)
    top_factors_1 = _build_top_factors(shap_dict_1, raw_features, X1, 1)

    checkpoints.append({
        'checkpoint': 1,
        'label': 'Before G1',
        'predicted_grade': predicted_g1,
        'actual_grade': actual_g1,
        'deviation': round(predicted_g1 - actual_g1, 1) if actual_g1 is not None else None,
        'risk_factor': cp1_risk,
        'risk_level': cp1_level,
        'top_factors': top_factors_1,
        'shap_values': shap_dict_1,
    })

    # ═══════════════════════════════════════════════════════════════════
    # CHECKPOINT 2: Before G2 — Use actual G1, predict G2
    # ═══════════════════════════════════════════════════════════════════
    g1_for_cp2 = actual_g1 if has_g1 else predicted_g1
    X2 = _preprocess_for_stage(raw_features, 2, g1_val=g1_for_cp2)
    predicted_g2 = float(_models[2].predict(X2)[0])
    predicted_g2 = max(0, min(20, round(predicted_g2, 1)))

    # Risk factor at checkpoint 2: compare predicted G1 vs actual G1 + predicted G2
    if has_g1:
        cp2_risk = _compute_risk_factor(predicted_g2, actual_grade=None)
        # Also factor in G1 deviation
        g1_deviation_risk = _compute_risk_factor(predicted_g1, actual_g1)
        cp2_risk = round(0.5 * cp2_risk + 0.5 * g1_deviation_risk, 4)
    else:
        cp2_risk = _compute_risk_factor(predicted_g2)

    cp2_level = _get_risk_level(cp2_risk)

    shap_dict_2, base_2 = _get_shap_explanation(X2, 2)
    top_factors_2 = _build_top_factors(shap_dict_2, raw_features, X2, 2)

    checkpoints.append({
        'checkpoint': 2,
        'label': 'Before G2',
        'predicted_grade': predicted_g2,
        'actual_grade': actual_g2,
        'deviation': round(predicted_g2 - actual_g2, 1) if actual_g2 is not None else None,
        'risk_factor': cp2_risk,
        'risk_level': cp2_level,
        'top_factors': top_factors_2,
        'shap_values': shap_dict_2,
    })

    # ═══════════════════════════════════════════════════════════════════
    # CHECKPOINT 3: Before G3 — Use actual G1 + G2, predict G3
    # ═══════════════════════════════════════════════════════════════════
    g2_for_cp3 = actual_g2 if has_g2 else predicted_g2
    X3 = _preprocess_for_stage(raw_features, 3, g1_val=g1_for_cp2, g2_val=g2_for_cp3)
    predicted_g3 = float(_models[3].predict(X3)[0])
    predicted_g3 = max(0, min(20, round(predicted_g3, 1)))

    # Final risk factor
    cp3_risk = _compute_risk_factor(predicted_g3)
    cp3_level = _get_risk_level(cp3_risk)

    shap_dict_3, base_3 = _get_shap_explanation(X3, 3)
    top_factors_3 = _build_top_factors(shap_dict_3, raw_features, X3, 3)

    checkpoints.append({
        'checkpoint': 3,
        'label': 'Before G3',
        'predicted_grade': predicted_g3,
        'actual_grade': None,  # G3 is what we're predicting
        'deviation': None,
        'risk_factor': cp3_risk,
        'risk_level': cp3_level,
        'top_factors': top_factors_3,
        'shap_values': shap_dict_3,
    })

    # ═══════════════════════════════════════════════════════════════════
    # Determine active checkpoint (latest one with available data)
    # ═══════════════════════════════════════════════════════════════════
    if has_g1 and has_g2:
        active_checkpoint = 3
    elif has_g1:
        active_checkpoint = 2
    else:
        active_checkpoint = 1

    active = checkpoints[active_checkpoint - 1]

    # Build overall result (backward compatible with existing API)
    return {
        'risk_score': active['risk_factor'],
        'risk_level': active['risk_level'],
        'at_risk': active['risk_factor'] >= 0.3,
        'predicted_g1': predicted_g1,
        'predicted_g2': predicted_g2,
        'predicted_g3': predicted_g3,
        'prediction_stage': f"checkpoint{active_checkpoint}",
        'shap_values': active['shap_values'],
        'top_risk_factors': active['top_factors'],
        'base_value': base_3,
        'checkpoints': checkpoints,
        'active_checkpoint': active_checkpoint,
    }


def predict_batch(students_features: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Run predictions for a batch of students."""
    results = []
    for features in students_features:
        try:
            result = predict_student(features)
            results.append(result)
        except Exception as e:
            results.append({
                'risk_score': 0.0,
                'risk_level': 'unknown',
                'at_risk': False,
                'predicted_g1': None,
                'predicted_g2': None,
                'predicted_g3': None,
                'prediction_stage': 'error',
                'error': str(e),
                'shap_values': {},
                'top_risk_factors': [],
                'checkpoints': [],
                'active_checkpoint': 0,
            })
    return results


def get_global_feature_importance() -> Dict[str, float]:
    """Return global feature importance from Stage 3 model."""
    if not _models:
        load_model()

    importances = _models[3].feature_importances_
    feature_names = _features[3]
    importance_dict = {
        feature_names[i]: round(float(importances[i]), 4)
        for i in range(len(feature_names))
    }
    return dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
