"""
ML Prediction Service
Loads trained Scikit-learn models (Crop Recommendation & Yield Prediction)
and optional TensorFlow disease model without ever fabricating predictions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
from PIL import Image

from ml.train_models import CROP_FEATURES, YIELD_CAT_FEATURES, YIELD_NUM_FEATURES, train_all_models

ROOT_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT_DIR / "ml" / "models"

_crop_model = None
_yield_model = None
_disease_model = None
_disease_labels: list[str] | None = None

DISEASE_GUIDANCE = {
    "healthy": (
        "Leaf appears healthy. Continue routine field scouting, balanced irrigation, "
        "and good field sanitation."
    ),
    "blight": (
        "Remove heavily infected leaves carefully, avoid overhead irrigation in the evening, "
        "ensure adequate plant spacing for airflow, and consult a local agricultural officer "
        "for approved fungicide options."
    ),
    "rust": (
        "Improve air circulation, avoid excess nitrogen fertilization, remove volunteer host "
        "plants, and seek regional extension advice on resistant varieties or targeted treatment."
    ),
    "spot": (
        "Avoid working in wet foliage, practice crop rotation, remove crop debris after harvest, "
        "and confirm diagnosis with your local agronomy center before spraying."
    ),
    "mildew": (
        "Reduce canopy humidity where possible, prune overcrowded growth, water at the root zone, "
        "and consult extension guidelines for safe management."
    ),
    "blast": (
        "Maintain proper water depth without drought stress, avoid excessive nitrogen, "
        "use certified disease-free seed, and seek local extension guidance."
    ),
}


def reload_models() -> None:
    global _crop_model, _yield_model, _disease_model, _disease_labels
    _crop_model = None
    _yield_model = None
    _disease_model = None
    _disease_labels = None


def _ensure_tabular_models() -> None:
    crop_path = MODELS_DIR / "crop_rf_model.joblib"
    yield_path = MODELS_DIR / "yield_rf_model.joblib"
    if not crop_path.exists() or not yield_path.exists():
        train_all_models()


def get_crop_model():
    global _crop_model
    if _crop_model is None:
        _ensure_tabular_models()
        model_path = MODELS_DIR / "crop_rf_model.joblib"
        try:
            _crop_model = joblib.load(model_path)
        except Exception:
            train_all_models()
            _crop_model = joblib.load(model_path)
    return _crop_model

def get_yield_model():
    global _yield_model
    if _yield_model is None:
        _ensure_tabular_models()
        model_path = MODELS_DIR / "yield_rf_model.joblib"
        try:
            _yield_model = joblib.load(model_path)
        except Exception:
            train_all_models()
            _yield_model = joblib.load(model_path)
    return _yield_model


def get_model_metrics() -> dict[str, Any]:
    metrics_path = MODELS_DIR / "metrics.json"
    if not metrics_path.exists():
        _ensure_tabular_models()
    if metrics_path.exists():
        with open(metrics_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def predict_crop(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    temperature: float,
    humidity: float,
    ph: float,
    rainfall: float,
    top_n: int = 5,
) -> dict[str, Any]:
    model = get_crop_model()
    features_df = pd.DataFrame(
        [[nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]],
        columns=CROP_FEATURES,
    )
    probabilities = model.predict_proba(features_df)[0]
    classes = model.classes_

    ranked_indices = np.argsort(probabilities)[::-1][:top_n]
    top_predictions = [
        {
            "crop": str(classes[idx]),
            "confidence": round(float(probabilities[idx]) * 100.0, 2),
        }
        for idx in ranked_indices
    ]

    return {
        "predicted_crop": top_predictions[0]["crop"],
        "confidence": top_predictions[0]["confidence"],
        "top_predictions": top_predictions,
        "model_name": "RandomForestClassifier",
    }


def predict_yield(
    crop: str,
    season: str,
    state: str,
    area_hectares: float,
    annual_rainfall_mm: float,
    fertilizer_kg_per_ha: float,
    pesticide_kg_per_ha: float,
) -> dict[str, Any]:
    model = get_yield_model()
    row = pd.DataFrame(
        [
            {
                "crop": crop.strip().lower(),
                "season": season.strip(),
                "state": state.strip(),
                "area_hectares": float(area_hectares),
                "annual_rainfall_mm": float(annual_rainfall_mm),
                "fertilizer_kg_per_ha": float(fertilizer_kg_per_ha),
                "pesticide_kg_per_ha": float(pesticide_kg_per_ha),
            }
        ],
        columns=YIELD_CAT_FEATURES + YIELD_NUM_FEATURES,
    )
    yield_per_ha = max(0.05, float(model.predict(row)[0]))
    total_tonnes = yield_per_ha * float(area_hectares)

    return {
        "predicted_yield_t_per_ha": round(yield_per_ha, 3),
        "estimated_total_tonnes": round(total_tonnes, 3),
        "model_name": "RandomForestRegressor",
    }


def get_disease_model_status() -> dict[str, Any]:
    model_path = MODELS_DIR / "plant_disease_model.keras"
    labels_path = MODELS_DIR / "disease_labels.json"
    tf_installed = False
    try:
        import tensorflow  # noqa: F401
        tf_installed = True
    except ImportError:
        tf_installed = False

    weights_present = model_path.exists() and labels_path.exists()
    return {
        "tensorflow_installed": tf_installed,
        "weights_present": weights_present,
        "ready": tf_installed and weights_present,
        "model_path": str(model_path),
        "labels_path": str(labels_path),
    }


def _match_preventive_guidance(label: str) -> str:
    lowered = label.lower()
    for key, text in DISEASE_GUIDANCE.items():
        if key in lowered:
            return text
    return (
        "Isolate affected foliage if symptoms spread, avoid excess leaf wetness, "
        "and verify the diagnosis with a local agricultural extension specialist."
    )


def predict_leaf_disease(image_path: str | Path) -> dict[str, Any]:
    """
    Runs real TensorFlow inference ONLY if TensorFlow and trained model weights exist.
    Never fabricates disease predictions when weights are absent.
    """
    global _disease_model, _disease_labels
    status = get_disease_model_status()
    if not status["ready"]:
        reasons = []
        if not status["tensorflow_installed"]:
            reasons.append("TensorFlow package is not installed in the active environment.")
        if not status["weights_present"]:
            reasons.append(
                "Trained model files (plant_disease_model.keras and disease_labels.json) "
                "were not found in ml/models/."
            )
        return {
            "model_available": False,
            "detected_disease": None,
            "confidence": None,
            "preventive_guidance": None,
            "status_message": " ".join(reasons),
        }

    import tensorflow as tf

    if _disease_model is None:
        _disease_model = tf.keras.models.load_model(MODELS_DIR / "plant_disease_model.keras")
        with open(MODELS_DIR / "disease_labels.json", "r", encoding="utf-8") as f:
            _disease_labels = json.load(f)

    img = Image.open(image_path).convert("RGB").resize((224, 224))
    arr = np.expand_dims(np.asarray(img, dtype=np.float32), axis=0)
    preds = _disease_model.predict(arr, verbose=0)[0]
    best_idx = int(np.argmax(preds))
    confidence = round(float(preds[best_idx]) * 100.0, 2)
    label = _disease_labels[best_idx] if _disease_labels and best_idx < len(_disease_labels) else f"Class_{best_idx}"
    clean_label = label.replace("___", " - ").replace("_", " ")

    return {
        "model_available": True,
        "detected_disease": clean_label,
        "confidence": confidence,
        "preventive_guidance": _match_preventive_guidance(clean_label),
        "status_message": "Prediction generated using trained TensorFlow MobileNetV2 model.",
    }
