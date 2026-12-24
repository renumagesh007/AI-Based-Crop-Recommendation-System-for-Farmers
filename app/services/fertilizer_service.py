"""
Rule-Based Fertilizer Recommendation Service
Provides transparent nutrient deficiency diagnostics, relevant fertilizer options,
and agricultural disclaimers without unsupported exact dosage claims.
"""

from __future__ import annotations

from typing import Any

AGRICULTURAL_DISCLAIMER = (
    "Disclaimer: These fertilizer suggestions are rule-based educational guidance derived from "
    "soil NPK and pH thresholds. Exact field application rates depend on crop stage, soil organic "
    "carbon, local soil testing lab reports, and regional agricultural extension guidelines. "
    "Always consult a certified agronomist or Krishi Vigyan Kendra (KVK) before field application."
)


def recommend_fertilizer(
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    ph: float,
    crop_name: str | None = None,
) -> dict[str, Any]:
    deficiencies = []
    suggestions = []
    explanations = []

    crop_label = crop_name.strip().title() if crop_name else "General Crops"

    if nitrogen < 45:
        deficiencies.append("Low Nitrogen (N)")
        suggestions.append("Urea (46% N) / Ammonium Sulfate / Vermicompost or Neem-Coated Urea")
        explanations.append(
            f"Measured Nitrogen ({nitrogen} kg/ha) is below the 45 kg/ha adequacy threshold. "
            "Nitrogen supports leaf chlorophyll synthesis and early vegetative vigor."
        )
    elif nitrogen > 130:
        explanations.append(
            f"Measured Nitrogen ({nitrogen} kg/ha) is already high; skip nitrogenous top-dressing "
            "to reduce lodging, groundwater leaching, and sap-sucking pest buildup."
        )

    if phosphorus < 30:
        deficiencies.append("Low Phosphorus (P)")
        suggestions.append("Single Super Phosphate (SSP) / Di-Ammonium Phosphate (DAP) / Bone Meal + PSB biofertilizer")
        explanations.append(
            f"Measured Phosphorus ({phosphorus} kg/ha) is below 30 kg/ha. Phosphorus is essential for "
            "early root branching, energy transfer (ATP), and flower/grain formation."
        )

    if potassium < 35:
        deficiencies.append("Low Potassium (K)")
        suggestions.append("Muriate of Potash (MOP) / Sulfate of Potash (SOP) / Wood Ash & Composted Banana Pseudostem")
        explanations.append(
            f"Measured Potassium ({potassium} kg/ha) is below 35 kg/ha. Potassium regulates stomatal "
            "water balance, stalk strength, and fruit/grain quality."
        )

    if ph < 5.8:
        deficiencies.append("Acidic Soil pH")
        suggestions.append("Agricultural Limestone / Dolomite + Well-Decomposed Farmyard Manure (FYM)")
        explanations.append(
            f"Soil pH ({ph}) is acidic (< 5.8), which can fix phosphorus and limit calcium/magnesium uptake. "
            "Soil amendment with agricultural lime helps raise pH gradually."
        )
    elif ph > 7.8:
        deficiencies.append("Alkaline Soil pH")
        suggestions.append("Agricultural Gypsum + Green Manure / Elemental Sulfur Compost")
        explanations.append(
            f"Soil pH ({ph}) is alkaline (> 7.8), which reduces iron, zinc, and phosphorus solubility. "
            "Organic matter and gypsum help improve soil structure and pH buffering."
        )

    if not deficiencies:
        deficiencies.append("No Major Macro-Nutrient Deficiency")
        suggestions.append("Balanced Organic Compost / Farmyard Manure (FYM) + Biofertilizers (Azospirillum / Phosphobacteria)")
        explanations.append(
            f"NPK levels (N:{nitrogen}, P:{phosphorus}, K:{potassium}) and pH ({ph}) are within a generally "
            f"balanced range for {crop_label}. Maintain soil organic matter rather than applying excess synthetic inputs."
        )

    if crop_name:
        crop_low = crop_name.strip().lower()
        if crop_low in {"chickpea", "mungbean", "blackgram", "lentil", "kidneybeans", "pigeonpeas", "mothbeans"}:
            explanations.append(
                f"Note for {crop_label}: As a leguminous pulse crop, Rhizobium seed inoculation helps "
                "fix atmospheric nitrogen naturally, reducing synthetic nitrogen needs."
            )
        elif crop_low in {"banana", "coconut", "grapes", "pomegranate"}:
            explanations.append(
                f"Note for {crop_label}: Fruit and plantation crops respond strongly to potassium and "
                "organic mulching during flowering and fruit filling."
            )

    return {
        "deficiencies_detected": ", ".join(deficiencies),
        "recommended_fertilizers": " | ".join(suggestions),
        "explanation": " ".join(explanations),
        "disclaimer": AGRICULTURAL_DISCLAIMER,
    }
