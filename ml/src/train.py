"""
FAILSAFE — Model Training (Cascading Grade Prediction)
=========================================================
Trains 3 XGBoost Regressor models:
  Stage 1: Demographics/behavior → predict G1
  Stage 2: Demographics/behavior + G1 → predict G2
  Stage 3: Demographics/behavior + G1 + G2 → predict G3
Risk classification: predicted_G3 < 10 → at-risk
"""

import pandas as pd
import numpy as np
import os
import json
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import KFold, cross_val_score
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score,
    accuracy_score, classification_report, confusion_matrix,
    roc_auc_score, f1_score
)
from xgboost import XGBRegressor

from preprocess import run_preprocessing_pipeline, MODELS_DIR, RISK_THRESHOLD

PLOTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'plots')
os.makedirs(PLOTS_DIR, exist_ok=True)


def train_stage_model(X_train, y_train, stage, tune=True):
    """Train an XGBRegressor for a given stage."""
    print(f"\n{'='*60}")
    print(f"STAGE {stage}: XGBoost Regressor — Predict {'G1' if stage==1 else 'G2' if stage==2 else 'G3'}")
    print(f"{'='*60}")

    model = XGBRegressor(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=3,
        reg_alpha=0.1,
        reg_lambda=1.5,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    # Cross-validation
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_mae = -cross_val_score(model, X_train, y_train, cv=cv, scoring='neg_mean_absolute_error')
    cv_rmse = np.sqrt(-cross_val_score(model, X_train, y_train, cv=cv, scoring='neg_mean_squared_error'))

    print(f"   CV MAE:  {cv_mae.mean():.3f} (+/- {cv_mae.std():.3f})")
    print(f"   CV RMSE: {cv_rmse.mean():.3f} (+/- {cv_rmse.std():.3f})")

    return model


def evaluate_stage(model, X_test, y_test, stage):
    """Evaluate a stage model on test data."""
    target = 'G1' if stage == 1 else 'G2' if stage == 2 else 'G3'
    y_pred = model.predict(X_test)

    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print(f"\n   [Stage {stage} Test] {target} prediction:")
    print(f"   MAE:  {mae:.3f} (avg error in grade points)")
    print(f"   RMSE: {rmse:.3f}")
    print(f"   R²:   {r2:.3f}")

    # Plot actual vs predicted
    fig, ax = plt.subplots(1, 1, figsize=(8, 6))
    ax.scatter(y_test, y_pred, alpha=0.4, s=20, color='#6366f1')
    ax.plot([0, 20], [0, 20], 'r--', alpha=0.5, linewidth=2)
    ax.set_xlabel(f'Actual {target}')
    ax.set_ylabel(f'Predicted {target}')
    ax.set_title(f'Stage {stage}: {target} — Actual vs Predicted (MAE={mae:.2f})')
    ax.set_xlim(-1, 21)
    ax.set_ylim(-1, 21)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, f'stage{stage}_{target.lower()}_scatter.png'), dpi=150)
    plt.close()

    return {
        'stage': stage,
        'target': target,
        'mae': float(mae),
        'rmse': float(rmse),
        'r2': float(r2),
        'predictions': y_pred
    }


def evaluate_risk_classification(g3_actual, g3_predicted, threshold=RISK_THRESHOLD):
    """
    Evaluate how well the cascading pipeline classifies at-risk students
    based on predicted G3 vs actual G3.
    """
    print(f"\n{'='*60}")
    print(f"RISK CLASSIFICATION (G3 < {threshold} → At-Risk)")
    print(f"{'='*60}")

    actual_risk = (g3_actual < threshold).astype(int)
    predicted_risk = (g3_predicted < threshold).astype(int)

    acc = accuracy_score(actual_risk, predicted_risk)
    f1 = f1_score(actual_risk, predicted_risk)

    print(classification_report(
        actual_risk, predicted_risk,
        target_names=['Not At-Risk', 'At-Risk']
    ))
    print(f"Risk Classification Accuracy: {acc:.4f}")
    print(f"Risk Classification F1:       {f1:.4f}")

    # Confusion matrix plot
    cm = confusion_matrix(actual_risk, predicted_risk)
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                xticklabels=['Not At-Risk', 'At-Risk'],
                yticklabels=['Not At-Risk', 'At-Risk'], ax=ax)
    ax.set_title(f'Risk Classification (from Predicted G3)\nAccuracy={acc:.1%}, F1={f1:.3f}')
    ax.set_ylabel('Actual')
    ax.set_xlabel('Predicted')
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, 'risk_classification_cm.png'), dpi=150)
    plt.close()

    return {
        'accuracy': float(acc),
        'f1_score': float(f1),
        'confusion_matrix': cm.tolist()
    }


def plot_feature_importance(model, feature_names, stage):
    """Plot feature importance for a stage model."""
    target = 'G1' if stage == 1 else 'G2' if stage == 2 else 'G3'
    importances = model.feature_importances_
    indices = np.argsort(importances)[-15:]

    fig, ax = plt.subplots(figsize=(10, 8))
    colors = ['#6366f1', '#8b5cf6', '#a78bfa'][stage - 1]
    ax.barh(range(len(indices)), importances[indices], color=colors, alpha=0.85)
    ax.set_yticks(range(len(indices)))
    ax.set_yticklabels([feature_names[i] for i in indices])
    ax.set_xlabel('Feature Importance (Gain)')
    ax.set_title(f'Stage {stage}: Top Features for Predicting {target}')
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, f'stage{stage}_feature_importance.png'), dpi=150)
    plt.close()


def run_training_pipeline():
    """
    Full 3-stage training pipeline.
    """
    print("=" * 60)
    print("FAILSAFE — Cascading Grade Prediction Training")
    print("=" * 60)

    # 1. Preprocessing (all 3 stages)
    stages = run_preprocessing_pipeline(use_both=True)

    all_metrics = {}
    models = {}

    # 2. Train each stage
    for s in [1, 2, 3]:
        key = f'stage{s}'
        data = stages[key]

        model = train_stage_model(data['X_train'], data['y_train'], s)
        metrics = evaluate_stage(model, data['X_test'], data['y_test'], s)
        plot_feature_importance(model, data['feature_names'], s)

        # Save model
        model_path = os.path.join(MODELS_DIR, f'stage{s}_model.pkl')
        joblib.dump(model, model_path)
        print(f"   [Stage {s}] Model saved to {model_path}")

        all_metrics[key] = metrics
        models[s] = model

    # 3. Full cascade evaluation — predict G3 using the 3-stage cascade
    print(f"\n{'='*60}")
    print("FULL CASCADE EVALUATION (Stage 1 → 2 → 3)")
    print(f"{'='*60}")

    # Stage 1: Predict G1 for test set
    s1_data = stages['stage1']
    g1_pred = models[1].predict(s1_data['X_test'])
    print(f"   Stage 1 → Predicted G1 (MAE={mean_absolute_error(s1_data['y_test'], g1_pred):.3f})")

    # For cascade: we need to build Stage 2/3 inputs with PREDICTED grades
    # Strategy: use inverse_transform to get unscaled data, replace grades, re-scale

    # Stage 2: inject predicted G1
    s2_data = stages['stage2']
    s2_scaler = s2_data['scaler']
    from preprocess import NUMERIC_FEATURES_BASE, DERIVED_FEATURES
    num_cols_s2 = [c for c in NUMERIC_FEATURES_BASE + DERIVED_FEATURES + ['G1'] if c in s2_data['X_test'].columns]
    
    X_s2_cascade = s2_data['X_test'].copy()
    # Unscale
    X_s2_cascade[num_cols_s2] = s2_scaler.inverse_transform(X_s2_cascade[num_cols_s2])
    # Replace G1 with predicted
    X_s2_cascade['G1'] = g1_pred
    # Re-scale
    X_s2_cascade[num_cols_s2] = s2_scaler.transform(X_s2_cascade[num_cols_s2])
    g2_pred = models[2].predict(X_s2_cascade)
    print(f"   Stage 2 → Predicted G2 (MAE={mean_absolute_error(s2_data['y_test'], g2_pred):.3f})")

    # Stage 3: inject predicted G1 + G2
    s3_data = stages['stage3']
    s3_scaler = s3_data['scaler']
    num_cols_s3 = [c for c in NUMERIC_FEATURES_BASE + DERIVED_FEATURES + ['G1', 'G2'] if c in s3_data['X_test'].columns]
    
    X_s3_cascade = s3_data['X_test'].copy()
    X_s3_cascade[num_cols_s3] = s3_scaler.inverse_transform(X_s3_cascade[num_cols_s3])
    X_s3_cascade['G1'] = g1_pred
    X_s3_cascade['G2'] = g2_pred
    X_s3_cascade[num_cols_s3] = s3_scaler.transform(X_s3_cascade[num_cols_s3])
    g3_pred_cascade = models[3].predict(X_s3_cascade)

    g3_actual = stages['g3_test'].values
    cascade_mae = mean_absolute_error(g3_actual, g3_pred_cascade)
    print(f"   Stage 3 → Predicted G3 (Cascade MAE={cascade_mae:.3f})")

    # Also evaluate Stage 3 with ACTUAL G1, G2 (best case)
    g3_pred_best = models[3].predict(s3_data['X_test'])
    best_mae = mean_absolute_error(g3_actual, g3_pred_best)
    print(f"   Stage 3 → Predicted G3 with actual G1+G2 (Best MAE={best_mae:.3f})")

    # 4. Risk classification from cascaded predictions
    cascade_risk = evaluate_risk_classification(g3_actual, g3_pred_cascade)
    best_risk = evaluate_risk_classification(g3_actual, g3_pred_best)

    all_metrics['cascade'] = {
        'g3_mae': float(cascade_mae),
        'risk_accuracy': cascade_risk['accuracy'],
        'risk_f1': cascade_risk['f1_score']
    }
    all_metrics['best_case'] = {
        'g3_mae': float(best_mae),
        'risk_accuracy': best_risk['accuracy'],
        'risk_f1': best_risk['f1_score']
    }

    # Save metrics
    metrics_path = os.path.join(MODELS_DIR, 'metrics.json')
    with open(metrics_path, 'w') as f:
        json.dump(all_metrics, f, indent=2, default=str)

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"{'Stage':<12} {'Target':<8} {'MAE':<10} {'RMSE':<10} {'R²':<10}")
    print("-" * 50)
    for s in [1, 2, 3]:
        m = all_metrics[f'stage{s}']
        print(f"Stage {s:<6} {m['target']:<8} {m['mae']:<10.3f} {m['rmse']:<10.3f} {m['r2']:<10.3f}")
    print(f"\nCascade (no grades) → G3 MAE: {cascade_mae:.3f}")
    print(f"Best case (G1+G2)   → G3 MAE: {best_mae:.3f}")
    print(f"\nRisk accuracy (cascade): {cascade_risk['accuracy']:.1%}")
    print(f"Risk accuracy (G1+G2):   {best_risk['accuracy']:.1%}")

    return models, all_metrics


if __name__ == '__main__':
    models, metrics = run_training_pipeline()
    print(f"\n✅ 3-stage training complete!")
