"""
Soil Analysis Service
Validates NPK, pH, and soil type inputs and generates diagnostic health scores and suitability insights.
"""

from __future__ import annotations

from typing import Any

VALID_SOIL_TYPES = [
    "Alluvial",
    "Black",
    "Red Loam",
    "Clay",
    "Clay Loam",
    "Loamy",
    "Sandy Loam",
    "Sandy",
    "Laterite",
    "Hill Soil",
]


def validate_soil_inputs(nitrogen: float, phosphorus: float, potassium: float, ph: float, soil_type: str) -> list[str]:
    errors = []
    if not (0 <= nitrogen <= 300):
        errors.append("Nitrogen (N) must be between 0 and 300 kg/ha.")
    if not (0 <= phosphorus <= 300):
        errors.append("Phosphorus (P) must be between 0 and 300 kg/ha.")
    if not (0 <= potassium <= 400):
        errors.append("Potassium (K) must be between 0 and 400 kg/ha.")
    if not (3.0 <= ph <= 10.0):
        errors.append("Soil pH must be between 3.0 and 10.0.")
    if not soil_type or len(soil_type.strip()) < 2:
        errors.append("Please select a valid soil type.")
    return errors


def _level_band(value: float, low_th: float, high_th: float) -> str:
    if value < low_th:
        return "Low"
    if value > high_th:
        return "High"
    return "Optimal"


def analyze_soil(nitrogen: float, phosphorus: float, potassium: float, ph: float, soil_type: str) -> dict[str, Any]:
    n_status = _level_band(nitrogen, 40.0, 120.0)
    p_status = _level_band(phosphorus, 30.0, 90.0)
    k_status = _level_band(potassium, 30.0, 120.0)

    if ph < 5.5:
        ph_status = "Strongly Acidic"
    elif ph < 6.0:
        ph_status = "Slightly Acidic"
    elif ph <= 7.5:
        ph_status = "Optimal / Neutral"
    elif ph <= 8.2:
        ph_status = "Slightly Alkaline"
    else:
        ph_status = "Strongly Alkaline"

    # Compute transparent 0-100 soil health score
    score = 100.0
    for status in (n_status, p_status, k_status):
        if status == "Low":
            score -= 15.0
        elif status == "High":
            score -= 6.0

    if ph < 5.5 or ph > 8.2:
        score -= 20.0
    elif ph < 6.0 or ph > 7.5:
        score -= 8.0

    score = max(15.0, min(100.0, round(score, 1)))

    if score >= 80:
        health_status = "Excellent"
    elif score >= 60:
        health_status = "Moderate"
    else:
        health_status = "Needs Attention"

    notes = []
    if n_status == "Low":
        notes.append("Nitrogen is low; vegetative growth may be restricted without organic compost or nitrogenous supplementation.")
    elif n_status == "High":
        notes.append("Nitrogen is elevated; avoid excess urea to prevent lodging and pest susceptibility.")
    if p_status == "Low":
        notes.append("Phosphorus is low; root establishment and flowering may benefit from phosphate-rich organic or mineral inputs.")
    if k_status == "Low":
        notes.append("Potassium is low; water regulation and disease resilience may improve with potash supplementation.")

    if ph < 5.8:
        notes.append("Acidic soil pH may limit phosphorus availability; agricultural lime can help buffer acidity over time.")
    elif ph > 7.8:
        notes.append("Alkaline soil pH may lock micronutrients like iron and zinc; gypsum and organic matter help balance pH.")
    else:
        notes.append("Soil pH is in a favorable range for nutrient uptake by most field and horticultural crops.")

    soil_lower = soil_type.lower()
    if "sandy" in soil_lower:
        notes.append("Sandy soils drain rapidly; split fertilizer applications and drip irrigation improve nutrient retention.")
    elif "clay" in soil_lower or "black" in soil_lower:
        notes.append("Clay/Black soils retain moisture well; ensure proper surface drainage during heavy monsoon rains.")
    elif "loam" in soil_lower or "alluvial" in soil_lower:
        notes.append("Loamy/Alluvial texture provides balanced aeration, drainage, and nutrient holding capacity.")

    return {
        "n_status": n_status,
        "p_status": p_status,
        "k_status": k_status,
        "ph_status": ph_status,
        "soil_health_score": score,
        "health_status": health_status,
        "suitability_notes": " ".join(notes),
    }
