"""
Smart Irrigation Advisory Service
Analyzes temperature, humidity, rainfall, and crop water demand to provide
advisory irrigation schedules and water conservation practices.
Note: Advisory only — does not control physical irrigation hardware.
"""

from __future__ import annotations

from typing import Any


def analyze_irrigation_needs(
    crop_name: str,
    water_level: str,
    water_mm_range: str,
    temperature: float,
    humidity: float,
    rainfall: float,
    soil_type: str = "Loamy",
) -> dict[str, Any]:
    level = (water_level or "Medium").capitalize()
    base_interval_days = {"High": 4, "Medium": 7, "Low": 11}.get(level, 7)

    # Adjust interval based on weather & soil
    evap_stress = "Moderate"
    if temperature >= 34 or humidity <= 40:
        evap_stress = "High"
        base_interval_days = max(2, base_interval_days - 2)
    elif temperature <= 22 and humidity >= 75:
        evap_stress = "Low"
        base_interval_days += 2

    if "sandy" in soil_type.lower():
        base_interval_days = max(2, base_interval_days - 1)
    elif "clay" in soil_type.lower() or "black" in soil_type.lower():
        base_interval_days += 1

    if rainfall >= 180:
        recommendation_status = "Delay Irrigation / Drainage Priority"
        schedule_note = (
            f"Recent/seasonal rainfall ({rainfall} mm) is substantial. Hold scheduled irrigation, "
            "monitor standing water, and keep field drainage channels clear."
        )
    elif rainfall >= 90 and level != "High":
        recommendation_status = "Supplemental Irrigation Only"
        schedule_note = (
            f"Moderate rainfall ({rainfall} mm) supports partial crop moisture. Check topsoil moisture "
            f"(5-8 cm depth) before irrigating every {base_interval_days + 2} days."
        )
    else:
        recommendation_status = "Regular Scheduled Irrigation Advised"
        schedule_note = (
            f"Suggested advisory interval: every {base_interval_days} days depending on growth stage "
            "and soil moisture feel test, prioritizing flowering and grain/fruit-filling stages."
        )

    water_saving_tips = [
        "Irrigate early morning (5:30 - 8:30 AM) or late afternoon to reduce evaporative losses.",
        "Use organic straw or crop-residue mulching around root zones to retain soil moisture.",
        "Adopt drip or micro-sprinkler systems for row and orchard crops where feasible.",
    ]
    if crop_name.lower() == "rice":
        water_saving_tips.append(
            "For paddy (rice), consider Alternate Wetting and Drying (AWD) during vegetative stages to conserve water."
        )
    if "sandy" in soil_type.lower():
        water_saving_tips.append(
            "Sandy soils lose moisture quickly: apply lighter, more frequent irrigation instead of heavy flooding."
        )

    return {
        "crop_name": crop_name.title(),
        "water_requirement_level": level,
        "water_requirement_mm": water_mm_range or "500 - 800 mm",
        "evapotranspiration_stress": evap_stress,
        "suggested_interval_days": base_interval_days,
        "recommendation_status": recommendation_status,
        "schedule_note": schedule_note,
        "water_saving_tips": water_saving_tips,
        "hardware_disclaimer": (
            "Advisory Only: This module provides agronomic irrigation guidance based on climate "
            "and crop data. It does not connect to or control physical pumps, valves, or IoT hardware."
        ),
    }
