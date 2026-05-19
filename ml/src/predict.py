"""
FAILSAFE — Prediction & SHAP Explainability Module
====================================================
Loads trained XGBoost model, runs predictions on student data,
and generates SHAP explanations (both global and per-student).
"""

import pandas as pd
import numpy as np
import os
import json
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import shap

from preprocess import (
    MODELS_DIR, PROCESSED_DATA_DIR,
    BINARY_FEATURES, CATEGORICAL_FEATURES, NUMERIC_FEATURES,
    DERIVED_FEATURES, RISK_THRESHOLD
)

PLOTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)


def load_model_artifacts():
    """
    Load the trained model, scaler, encoders, and feature names.
    """
    model = joblib.load(os.path.join(MODELS_DIR, 'xgb_model.pkl'))
    scaler = joblib.load(os.path.join(MODELS_DIR, 'scaler.pkl'))
    encoders = joblib.load(os.path.join(MODELS_DIR, 'encoders.pkl'))
    feature_names = joblib.load(os.path.join(MODELS_DIR, 'feature_names.pkl'))

    print(f"[INFO] Model loaded. Features: {len(feature_names)}")
    return model, scaler, encoders, feature_names


def preprocess_single_student(student_data, scaler, encoders, feature_names):
    """
    Preprocess a single student's raw data for prediction.
    
    Args:
        student_data: dict with raw feature values
        scaler: fitted StandardScaler
        encoders: fitted LabelEncoders for binary features
        feature_names: list of expected feature names (post-encoding)
    
    Returns:
        pd.DataFrame: preprocessed feature row ready for prediction
    """
    df = pd.DataFrame([student_data])

    # Encode binary features
    for col in BINARY_FEATURES:
        if col in df.columns and col in encoders:
            df[col] = encoders[col].transform(df[col])

    # Engineer derived features
    if 'Medu' in df.columns and 'Fedu' in df.columns:
        df['parent_edu_avg'] = (df['Medu'] + df['Fedu']) / 2.0
    if 'Dalc' in df.columns and 'Walc' in df.columns:
        df['alcohol_total'] = df['Dalc'] + df['Walc']

    # One-hot encode
    df = pd.get_dummies(df, columns=[c for c in CATEGORICAL_FEATURES if c in df.columns], drop_first=True)

    # Drop target columns if present
    for col in ['G1', 'G2', 'G3', 'at_risk', 'risk_level', 'subject']:
        if col in df.columns:
            df = df.drop(columns=[col])

    # Align columns with training features
    for col in feature_names:
        if col not in df.columns:
            df[col] = 0
    df = df[feature_names]

    # Scale numeric features
    if scaler is not None:
        numeric_cols = [c for c in NUMERIC_FEATURES + DERIVED_FEATURES if c in df.columns]
        df[numeric_cols] = scaler.transform(df[numeric_cols])

    return df


def get_risk_level(risk_score):
    """
    Convert probability score to risk level category.
    """
    if risk_score >= 0.75:
        return 'critical'
    elif risk_score >= 0.50:
        return 'high'
    elif risk_score >= 0.30:
        return 'medium'
    else:
        return 'low'


def predict_with_explanation(student_data, model=None, scaler=None, encoders=None,
                              feature_names=None, explainer=None):
    """
    Predict risk for a single student and generate SHAP explanation.
    
    Args:
        student_data: dict with raw feature values
        model, scaler, encoders, feature_names: model artifacts (loaded if None)
        explainer: pre-initialized SHAP TreeExplainer (created if None)
    
    Returns:
        dict: {
            'risk_score': float (0-1),
            'risk_level': str,
            'at_risk': bool,
            'shap_values': dict of feature→SHAP value,
            'top_risk_factors': list of top 5 contributing features,
            'base_value': float
        }
    """
    if model is None:
        model, scaler, encoders, feature_names = load_model_artifacts()
    if explainer is None:
        explainer = shap.TreeExplainer(model)

    # Preprocess
    X = preprocess_single_student(student_data, scaler, encoders, feature_names)

    # Predict
    risk_score = float(model.predict_proba(X)[:, 1][0])
    risk_level = get_risk_level(risk_score)
    at_risk = risk_score >= 0.5

    # SHAP explanation
    shap_values = explainer.shap_values(X)
    if isinstance(shap_values, list):
        # For binary classification, take the positive class
        shap_vals = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
    else:
        shap_vals = shap_values[0]

    base_value = float(explainer.expected_value)
    if isinstance(explainer.expected_value, (list, np.ndarray)):
        base_value = float(explainer.expected_value[1]) if len(explainer.expected_value) > 1 else float(explainer.expected_value[0])

    # Build feature → SHAP value mapping
    shap_dict = {}
    for i, fname in enumerate(feature_names):
        shap_dict[fname] = float(shap_vals[i])

    # Top risk factors (sorted by absolute SHAP value)
    sorted_factors = sorted(shap_dict.items(), key=lambda x: abs(x[1]), reverse=True)
    top_factors = [
        {
            'feature': name,
            'shap_value': round(value, 4),
            'direction': 'increases_risk' if value > 0 else 'decreases_risk',
            'feature_value': float(X[name].values[0])
        }
        for name, value in sorted_factors[:8]
    ]

    return {
        'risk_score': round(risk_score, 4),
        'risk_level': risk_level,
        'at_risk': at_risk,
        'shap_values': {k: round(v, 4) for k, v in shap_dict.items()},
        'top_risk_factors': top_factors,
        'base_value': round(base_value, 4)
    }


def batch_predict_with_explanations(X_test, model=None, feature_names=None):
    """
    Run predictions and SHAP for a batch of preprocessed students.
    Returns list of result dicts and the raw SHAP values.
    """
    if model is None:
        model, _, _, feature_names = load_model_artifacts()

    explainer = shap.TreeExplainer(model)

    # Predictions
    risk_scores = model.predict_proba(X_test)[:, 1]

    # SHAP values for entire batch
    shap_values = explainer.shap_values(X_test)
    if isinstance(shap_values, list):
        shap_vals = shap_values[1] if len(shap_values) > 1 else shap_values[0]
    else:
        shap_vals = shap_values

    base_value = explainer.expected_value
    if isinstance(base_value, (list, np.ndarray)):
        base_value = base_value[1] if len(base_value) > 1 else base_value[0]

    results = []
    for i in range(len(X_test)):
        shap_dict = {feature_names[j]: float(shap_vals[i][j]) for j in range(len(feature_names))}
        sorted_factors = sorted(shap_dict.items(), key=lambda x: abs(x[1]), reverse=True)

        results.append({
            'risk_score': round(float(risk_scores[i]), 4),
            'risk_level': get_risk_level(float(risk_scores[i])),
            'at_risk': float(risk_scores[i]) >= 0.5,
            'top_risk_factors': [
                {
                    'feature': name,
                    'shap_value': round(value, 4),
                    'direction': 'increases_risk' if value > 0 else 'decreases_risk'
                }
                for name, value in sorted_factors[:5]
            ]
        })

    return results, shap_vals, float(base_value)


def generate_global_shap_plots(model, X_test, feature_names):
    """
    Generate and save global SHAP summary plots.
    """
    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_test)

    if isinstance(shap_values, list):
        sv = shap_values[1] if len(shap_values) > 1 else shap_values[0]
    else:
        sv = shap_values

    # 1. Beeswarm / Summary plot
    fig, ax = plt.subplots(figsize=(12, 8))
    shap.summary_plot(sv, X_test, feature_names=feature_names, show=False, max_display=15)
    plt.title('SHAP Feature Importance — Global Summary')
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, 'shap_summary.png'), dpi=150, bbox_inches='tight')
    plt.close()

    # 2. Bar plot (mean |SHAP|)
    fig, ax = plt.subplots(figsize=(10, 8))
    shap.summary_plot(sv, X_test, feature_names=feature_names, plot_type='bar',
                      show=False, max_display=15)
    plt.title('SHAP Mean Absolute Impact')
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, 'shap_bar.png'), dpi=150, bbox_inches='tight')
    plt.close()

    print(f"[INFO] SHAP global plots saved to {PLOTS_DIR}/")

    # Return mean absolute SHAP for API
    mean_abs_shap = np.abs(sv).mean(axis=0)
    global_importance = {
        feature_names[i]: round(float(mean_abs_shap[i]), 4)
        for i in range(len(feature_names))
    }
    global_importance = dict(sorted(global_importance.items(), key=lambda x: x[1], reverse=True))

    return global_importance


def generate_student_shap_plot(student_index, shap_vals, base_value, X_test, feature_names):
    """
    Generate waterfall plot for a single student.
    """
    if isinstance(X_test, pd.DataFrame):
        X_row = X_test.iloc[student_index:student_index+1]
    else:
        X_row = X_test[student_index:student_index+1]

    explanation = shap.Explanation(
        values=shap_vals[student_index],
        base_values=base_value,
        data=X_row.values[0] if hasattr(X_row, 'values') else X_row[0],
        feature_names=feature_names
    )

    fig, ax = plt.subplots(figsize=(10, 8))
    shap.plots.waterfall(explanation, show=False, max_display=10)
    plt.title(f'SHAP Explanation — Student #{student_index}')
    plt.tight_layout()
    plot_path = os.path.join(PLOTS_DIR, f'shap_waterfall_student_{student_index}.png')
    plt.savefig(plot_path, dpi=150, bbox_inches='tight')
    plt.close()

    return plot_path


if __name__ == '__main__':
    # Load model and test data
    model, scaler, encoders, feature_names = load_model_artifacts()

    X_test = pd.read_csv(os.path.join(PROCESSED_DATA_DIR, 'X_test.csv'))
    y_test = pd.read_csv(os.path.join(PROCESSED_DATA_DIR, 'y_test.csv'))

    # Batch predictions
    results, shap_vals, base_value = batch_predict_with_explanations(X_test, model, feature_names)

    # Global SHAP
    global_importance = generate_global_shap_plots(model, X_test, feature_names)
    print("\nTop 10 Global Risk Factors:")
    for i, (feat, imp) in enumerate(list(global_importance.items())[:10]):
        print(f"  {i+1}. {feat}: {imp}")

    # Sample student explanation
    print("\nSample Student #0 Prediction:")
    r = results[0]
    print(f"  Risk Score: {r['risk_score']}")
    print(f"  Risk Level: {r['risk_level']}")
    print(f"  Top Factors:")
    for f in r['top_risk_factors']:
        print(f"    - {f['feature']}: {f['shap_value']} ({f['direction']})")

    # Generate waterfall for first 3 students
    for i in range(min(3, len(X_test))):
        path = generate_student_shap_plot(i, shap_vals, base_value, X_test, feature_names)
        print(f"  Waterfall plot saved: {path}")

    print(f"\n✅ Prediction & SHAP analysis complete!")
