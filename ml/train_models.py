"""
Train and evaluate ML models for:
1. AI Crop Recommendation (RandomForestClassifier)
2. Crop Yield Prediction (RandomForestRegressor)

Saves trained artifacts and evaluation metrics to ml/models/.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASETS_DIR = ROOT_DIR / "datasets"
MODELS_DIR = ROOT_DIR / "ml" / "models"

CROP_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
YIELD_CAT_FEATURES = ["crop", "season", "state"]
YIELD_NUM_FEATURES = [
    "area_hectares",
    "annual_rainfall_mm",
    "fertilizer_kg_per_ha",
    "pesticide_kg_per_ha",
]


def ensure_datasets_exist() -> None:
    crop_csv = DATASETS_DIR / "crop_recommendation.csv"
    yield_csv = DATASETS_DIR / "crop_yield.csv"
    if not crop_csv.exists() or not yield_csv.exists():
        from datasets.generate_datasets import main as generate_all
        generate_all()


def train_crop_recommendation_model(crop_csv: Path | None = None) -> dict:
    crop_csv = crop_csv or (DATASETS_DIR / "crop_recommendation.csv")
    df = pd.read_csv(crop_csv)
    required_cols = set(CROP_FEATURES + ["label"])
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Crop dataset missing required columns: {sorted(missing)}")

    df = df.dropna(subset=CROP_FEATURES + ["label"]).copy()
    df["label"] = df["label"].astype(str).str.strip().str.lower()

    X = df[CROP_FEATURES]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=50,
        max_depth=16,
        min_samples_split=3,
        random_state=42,
        n_jobs=1,
    )
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)

    cv_scores = cross_val_score(clf, X, y, cv=2, scoring="accuracy", n_jobs=1)
    feature_importance = {
        feat: round(float(imp), 4)
        for feat, imp in zip(CROP_FEATURES, clf.feature_importances_)
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(clf, MODELS_DIR / "crop_rf_model.joblib")

    return {
        "model_name": "RandomForestClassifier",
        "dataset_file": crop_csv.name,
        "total_rows": int(len(df)),
        "num_classes": int(y.nunique()),
        "classes": sorted(y.unique().tolist()),
        "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "cv_accuracy_mean": round(float(np.mean(cv_scores)), 4),
        "feature_importance": feature_importance,
    }


def train_yield_prediction_model(yield_csv: Path | None = None) -> dict:
    yield_csv = yield_csv or (DATASETS_DIR / "crop_yield.csv")
    df = pd.read_csv(yield_csv)
    required_cols = set(YIELD_CAT_FEATURES + YIELD_NUM_FEATURES + ["yield_tonnes_per_ha"])
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Yield dataset missing required columns: {sorted(missing)}")

    df = df.dropna(subset=list(required_cols)).copy()
    df["crop"] = df["crop"].astype(str).str.strip().str.lower()

    X = df[YIELD_CAT_FEATURES + YIELD_NUM_FEATURES]
    y = df["yield_tonnes_per_ha"].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), YIELD_CAT_FEATURES),
            ("num", "passthrough", YIELD_NUM_FEATURES),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=50,
                    max_depth=18,
                    min_samples_split=3,
                    random_state=42,
                    n_jobs=1,
                ),
            ),
        ]
    )
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODELS_DIR / "yield_rf_model.joblib")

    return {
        "model_name": "RandomForestRegressor",
        "dataset_file": yield_csv.name,
        "total_rows": int(len(df)),
        "crops_supported": sorted(df["crop"].unique().tolist()),
        "seasons_supported": sorted(df["season"].unique().tolist()),
        "states_supported": sorted(df["state"].unique().tolist()),
        "r2_score": round(float(r2_score(y_test, y_pred)), 4),
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
        "rmse": round(float(root_mean_squared_error(y_test, y_pred)), 4),
    }


def train_all_models() -> dict:
    ensure_datasets_exist()
    crop_metrics = train_crop_recommendation_model()
    yield_metrics = train_yield_prediction_model()

    metrics_payload = {
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "crop_recommendation": crop_metrics,
        "yield_prediction": yield_metrics,
    }
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODELS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)
    return metrics_payload


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT_DIR))
    metrics = train_all_models()
    print(json.dumps(metrics, indent=2))
