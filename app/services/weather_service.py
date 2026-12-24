"""
Weather Analysis Service
Integrates OpenWeatherMap live weather API when OPENWEATHER_API_KEY is configured.
Provides manual input and clearly labeled sample climate presets when API key is unavailable.
"""

from __future__ import annotations

from typing import Any
import requests

SAMPLE_REGIONAL_WEATHER = {
    "Thanjavur, Tamil Nadu": {
        "temperature": 29.5,
        "humidity": 78.0,
        "rainfall": 145.0,
        "condition": "Humid Monsoon Breeze (Sample Data)",
    },
    "Coimbatore, Tamil Nadu": {
        "temperature": 26.8,
        "humidity": 68.0,
        "rainfall": 82.0,
        "condition": "Partly Cloudy (Sample Data)",
    },
    "Madurai, Tamil Nadu": {
        "temperature": 31.4,
        "humidity": 61.0,
        "rainfall": 65.0,
        "condition": "Warm & Dry (Sample Data)",
    },
    "Ludhiana, Punjab": {
        "temperature": 24.2,
        "humidity": 64.0,
        "rainfall": 90.0,
        "condition": "Mild Clear Sky (Sample Data)",
    },
    "Nashik, Maharashtra": {
        "temperature": 25.5,
        "humidity": 70.0,
        "rainfall": 105.0,
        "condition": "Pleasant Seasonal (Sample Data)",
    },
}


def validate_weather_inputs(temperature: float, humidity: float, rainfall: float) -> list[str]:
    errors = []
    if not (-5.0 <= temperature <= 55.0):
        errors.append("Temperature must be between -5°C and 55°C.")
    if not (5.0 <= humidity <= 100.0):
        errors.append("Humidity must be between 5% and 100%.")
    if not (0.0 <= rainfall <= 3000.0):
        errors.append("Rainfall must be between 0 mm and 3000 mm.")
    return errors


def fetch_live_weather(city: str, api_key: str) -> dict[str, Any]:
    """Fetch live weather from OpenWeatherMap Current Weather API."""
    if not api_key:
        return {
            "success": False,
            "error": "OPENWEATHER_API_KEY is not configured in environment variables.",
        }
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": city, "appid": api_key, "units": "metric"},
            timeout=8,
        )
        if resp.status_code != 200:
            detail = resp.json().get("message", f"HTTP {resp.status_code}") if resp.headers.get("content-type", "").startswith("application/json") else f"HTTP {resp.status_code}"
            return {"success": False, "error": f"Weather API returned an error: {detail}"}
        data = resp.json()
        rain_1h = float(data.get("rain", {}).get("1h", 0.0))
        rain_3h = float(data.get("rain", {}).get("3h", 0.0))
        # OpenWeather returns short-window rain; default seasonal rainfall estimate can be adjusted by user
        observed_rain = rain_1h if rain_1h > 0 else rain_3h
        return {
            "success": True,
            "location_name": f"{data.get('name', city)}, {data.get('sys', {}).get('country', '')}".strip(", "),
            "temperature": round(float(data["main"]["temp"]), 2),
            "humidity": round(float(data["main"]["humidity"]), 2),
            "rainfall": round(observed_rain, 2),
            "weather_condition": data.get("weather", [{}])[0].get("description", "Clear").title(),
            "data_source": "live_api",
        }
    except requests.RequestException as exc:
        return {"success": False, "error": f"Unable to reach OpenWeatherMap API: {exc}"}


def generate_weather_advisory(temperature: float, humidity: float, rainfall: float) -> dict[str, Any]:
    suggestions = []
    alerts = []

    if temperature >= 35.0:
        suggestions.append("High daytime heat detected: schedule irrigation during early morning or late evening to minimize evaporation.")
        alerts.append(("Heat Stress Alert", f"Temperature is {temperature}°C. Provide protective mulching and monitor sensitive seedlings."))
    elif temperature <= 14.0:
        suggestions.append("Cool temperatures detected: favor rabi/cool-season crops and protect young nurseries from cold stress.")
    else:
        suggestions.append("Temperature is within an optimal band for active crop growth and pollination.")

    if humidity >= 82.0:
        suggestions.append("High relative humidity increases fungal and leaf blight risk: avoid overhead sprinkling and inspect lower leaves regularly.")
        alerts.append(("High Humidity Disease Watch", f"Humidity is {humidity}%. Scout crops for blight, mildew, or blast symptoms."))
    elif humidity <= 30.0:
        suggestions.append("Low humidity increases crop transpiration: consider windbreaks or soil moisture conservation mulches.")

    if rainfall >= 200.0:
        suggestions.append("Heavy rainfall range: clear field drainage channels to prevent root waterlogging and hold fertilizer top-dressing.")
        alerts.append(("Heavy Rainfall Alert", f"Rainfall is {rainfall} mm. Ensure field drainage and delay chemical spraying."))
    elif rainfall < 45.0:
        suggestions.append("Low rainfall conditions: prioritize drought-tolerant crops (pulses/millets) or supplemental drip irrigation.")
    else:
        suggestions.append("Moderate rainfall supports steady soil moisture recharge for seasonal cultivation.")

    return {
        "advisory_summary": " ".join(suggestions),
        "alerts": alerts,
    }
