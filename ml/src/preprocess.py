"""
FAILSAFE — Preprocessing Module (Cascading Grade Prediction)
===============================================================
3-stage pipeline:
  Stage 1: Demographics/behavior → predict G1
  Stage 2: Demographics/behavior + G1 → predict G2
  Stage 3: Demographics/behavior + G1 + G2 → predict G3
Risk flag: predicted G3 < 10 → at-risk
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import os

# ─── Constants ───────────────────────────────────────────────────────────────

RAW_DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw')
PROCESSED_DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'processed')
MODELS_DIR = os.path.join(os.path.dirname(__file__), '..', 'models')

# Risk threshold: students with G3 < 10 are considered at-risk
RISK_THRESHOLD = 10

# Binary features that need yes/no → 1/0 encoding
BINARY_FEATURES = [
    'schoolsup', 'famsup', 'paid', 'activities',
    'nursery', 'higher', 'internet', 'romantic'
]

# Categorical features that need one-hot encoding
CATEGORICAL_FEATURES = ['school', 'sex', 'address', 'famsize', 'Pstatus',
                        'Mjob', 'Fjob', 'reason', 'guardian']

# Base numeric features (demographics + behavior — NO grades)
NUMERIC_FEATURES_BASE = [
    'age', 'Medu', 'Fedu', 'traveltime', 'studytime', 'failures',
    'famrel', 'freetime', 'goout', 'Dalc', 'Walc', 'health', 'absences'
]

# Derived features
DERIVED_FEATURES = ['parent_edu_avg', 'alcohol_total']


def load_raw_data(use_both=True):
    """
    Load raw CSV data from the UCI Student Performance dataset.
    """
    mat_path = os.path.join(RAW_DATA_DIR, 'student-mat.csv')
    por_path = os.path.join(RAW_DATA_DIR, 'student-por.csv')

    df_mat = pd.read_csv(mat_path)
    df_mat['subject'] = 'math'

    if use_both and os.path.exists(por_path):
        df_por = pd.read_csv(por_path)
        df_por['subject'] = 'portuguese'
        df = pd.concat([df_mat, df_por], ignore_index=True)
    else:
        df = df_mat

    print(f"[INFO] Loaded {len(df)} records ({df['subject'].value_counts().to_dict()})")
    return df


def engineer_features(df):
    """Create derived features from existing columns."""
    df = df.copy()
    df['parent_edu_avg'] = (df['Medu'] + df['Fedu']) / 2.0
    df['alcohol_total'] = df['Dalc'] + df['Walc']
    return df


def encode_features(df):
    """
    Encode categorical and binary features.
    Returns encoded dataframe and the label encoders used.
    """
    df = df.copy()
    encoders = {}

    # Binary features: yes/no → 1/0
    for col in BINARY_FEATURES:
        if col in df.columns:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col])
            encoders[col] = le

    # One-hot encode categorical features
    df = pd.get_dummies(df, columns=CATEGORICAL_FEATURES, drop_first=True)

    return df, encoders


def prepare_stage_data(df, stage):
    """
    Prepare features and target for a specific stage.
    
    Stage 1: features = demographics/behavior only, target = G1
    Stage 2: features = demographics/behavior + G1, target = G2
    Stage 3: features = demographics/behavior + G1 + G2, target = G3
    """
    # Columns that are never features
    always_drop = ['at_risk', 'risk_level', 'subject']

    if stage == 1:
        target_col = 'G1'
        drop_cols = ['G1', 'G2', 'G3'] + always_drop
    elif stage == 2:
        target_col = 'G2'
        drop_cols = ['G2', 'G3'] + always_drop  # Keep G1 as feature
    elif stage == 3:
        target_col = 'G3'
        drop_cols = ['G3'] + always_drop  # Keep G1, G2 as features
    else:
        raise ValueError(f"Invalid stage: {stage}")

    y = df[target_col].copy().astype(float)
    drop_cols = [c for c in drop_cols if c in df.columns]
    X = df.drop(columns=drop_cols)

    return X, y


def scale_features(X_train, X_test, stage):
    """
    Apply StandardScaler to numeric features.
    Grade features (G1, G2) are also scaled when present.
    """
    scaler = StandardScaler()

    # Build list of numeric columns to scale
    numeric_cols = NUMERIC_FEATURES_BASE + DERIVED_FEATURES
    if stage >= 2:
        numeric_cols = numeric_cols + ['G1']
    if stage >= 3:
        numeric_cols = numeric_cols + ['G2']

    numeric_cols = [c for c in numeric_cols if c in X_train.columns]

    X_train_scaled = X_train.copy()
    X_test_scaled = X_test.copy()

    X_train_scaled[numeric_cols] = scaler.fit_transform(X_train[numeric_cols])
    X_test_scaled[numeric_cols] = scaler.transform(X_test[numeric_cols])

    return X_train_scaled, X_test_scaled, scaler


def run_preprocessing_pipeline(use_both=True, test_size=0.2, random_state=42):
    """
    Full 3-stage preprocessing pipeline.
    
    Returns:
        dict with keys for each stage: stage1, stage2, stage3
        Each stage dict has: X_train, X_test, y_train, y_test, scaler, feature_names
        Also: encoders, df_raw
    """
    os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)

    # 1. Load data
    df = load_raw_data(use_both=use_both)
    df_raw = df.copy()

    # 2. Create risk labels (for analysis, not training targets)
    df['at_risk'] = (df['G3'] < RISK_THRESHOLD).astype(int)
    conditions = [df['G3'] >= 14, df['G3'] >= 10, df['G3'] >= 7, df['G3'] < 7]
    labels = ['low', 'medium', 'high', 'critical']
    df['risk_level'] = np.select(conditions, labels, default='medium')
    print(f"[INFO] Risk distribution: {df['risk_level'].value_counts().to_dict()}")

    # 3. Feature engineering
    df = engineer_features(df)

    # 4. Encode features
    df, encoders = encode_features(df)

    # 5. Split ONCE (same rows for all stages for consistency)
    indices = np.arange(len(df))
    train_idx, test_idx = train_test_split(
        indices, test_size=test_size, random_state=random_state,
        stratify=df['at_risk']
    )

    # 6. Prepare each stage
    stages = {}
    for stage in [1, 2, 3]:
        X, y = prepare_stage_data(df, stage)

        X_train, X_test = X.iloc[train_idx].copy(), X.iloc[test_idx].copy()
        y_train, y_test = y.iloc[train_idx].copy(), y.iloc[test_idx].copy()

        # Scale
        X_train, X_test, scaler = scale_features(X_train, X_test, stage)

        feature_names = list(X_train.columns)

        stages[f'stage{stage}'] = {
            'X_train': X_train,
            'X_test': X_test,
            'y_train': y_train,
            'y_test': y_test,
            'scaler': scaler,
            'feature_names': feature_names,
        }

        # Save artifacts
        joblib.dump(scaler, os.path.join(MODELS_DIR, f'scaler_stage{stage}.pkl'))
        joblib.dump(feature_names, os.path.join(MODELS_DIR, f'feature_names_stage{stage}.pkl'))

        print(f"[Stage {stage}] Features: {len(feature_names)}, "
              f"Target: {'G1' if stage==1 else 'G2' if stage==2 else 'G3'}, "
              f"Train: {len(X_train)}, Test: {len(X_test)}")

    # Save encoders (shared across stages)
    joblib.dump(encoders, os.path.join(MODELS_DIR, 'encoders.pkl'))

    # Also save the G3 raw values for the test set (for risk evaluation)
    stages['df_raw'] = df_raw
    stages['encoders'] = encoders
    stages['test_idx'] = test_idx
    stages['g3_test'] = df['G3'].iloc[test_idx].copy()

    print(f"\n[INFO] 3-stage preprocessing complete. Artifacts saved to {MODELS_DIR}")
    return stages


if __name__ == '__main__':
    stages = run_preprocessing_pipeline(use_both=True)
    for s in [1, 2, 3]:
        key = f'stage{s}'
        print(f"\n✅ Stage {s}: {len(stages[key]['feature_names'])} features, "
              f"target mean={stages[key]['y_train'].mean():.1f}")
