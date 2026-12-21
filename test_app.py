from __future__ import annotations

from io import BytesIO
from pathlib import Path
import sys

import pytest
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from config import TestConfig


@pytest.fixture()
def client(tmp_path):
    class LocalTestConfig(TestConfig):
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    flask_app = create_app(LocalTestConfig)
    with flask_app.test_client() as c:
        yield c


def login_as(client, email: str, password: str):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_home_and_health(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Smart Agriculture" in resp.data

    health = client.get("/health")
    assert health.status_code == 200
    payload = health.get_json()
    assert payload["status"] == "ok"
    assert payload["crop_model_ready"] is True
    assert payload["yield_model_ready"] is True


def test_registration_login_and_profile(client):
    reg = client.post(
        "/register",
        data={
            "full_name": "Test Farmer",
            "email": "testfarmer@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
            "state": "Tamil Nadu",
            "district": "Madurai",
            "primary_soil_type": "Red Loam",
            "preferred_language": "en",
        },
        follow_redirects=True,
    )
    assert reg.status_code == 200
    assert b"Registration successful" in reg.data

    log = login_as(client, "testfarmer@example.com", "Password123")
    assert log.status_code == 200
    assert b"Test Farmer" in log.data

    prof = client.post(
        "/profile",
        data={
            "action": "update_profile",
            "full_name": "Test Farmer Updated",
            "phone": "9999999999",
            "state": "Tamil Nadu",
            "district": "Madurai",
            "village": "Melur",
            "farm_size_hectares": "3.5",
            "primary_soil_type": "Loamy",
            "irrigation_source": "Drip",
            "preferred_language": "ta",
            "preferred_crops": "rice, maize",
        },
        follow_redirects=True,
    )
    assert prof.status_code == 200
    assert b"Farmer profile updated" in prof.data


def test_all_farmer_modules_and_pdfs(client):
    login_as(client, "farmer@smartagri.local", "Farmer@123")

    # 1. Soil Analysis
    r_soil = client.post(
        "/soil",
        data={"nitrogen": "85", "phosphorus": "46", "potassium": "42", "ph": "6.5", "soil_type": "Alluvial"},
        follow_redirects=True,
    )
    assert r_soil.status_code == 200
    assert b"Diagnostic Summary" in r_soil.data

    # 2. Weather Analysis (manual & sample)
    r_weather = client.post(
        "/weather",
        data={"action": "manual", "location_name": "Test Farm", "temperature": "25.5", "humidity": "80", "rainfall": "210"},
        follow_redirects=True,
    )
    assert r_weather.status_code == 200
    assert b"Agronomic Advisory" in r_weather.data

    # 3. AI Crop Recommendation (Random Forest)
    r_crop = client.post(
        "/crop-recommendation",
        data={
            "nitrogen": "80",
            "phosphorus": "48",
            "potassium": "40",
            "temperature": "24.0",
            "humidity": "82.0",
            "ph": "6.4",
            "rainfall": "235.0",
        },
        follow_redirects=True,
    )
    assert r_crop.status_code == 200
    assert b"Top ML Prediction" in r_crop.data
    assert b"Rice" in r_crop.data

    # 4. Crop Comparison
    r_comp = client.post("/crop-comparison", data={"crops": ["rice", "maize", "chickpea"]}, follow_redirects=True)
    assert r_comp.status_code == 200
    assert b"Growing Duration" in r_comp.data

    # 5. Fertilizer Recommendation
    r_fert = client.post(
        "/fertilizer",
        data={"crop_name": "rice", "nitrogen": "25", "phosphorus": "20", "potassium": "25", "ph": "5.4"},
        follow_redirects=True,
    )
    assert r_fert.status_code == 200
    assert b"Low Nitrogen (N)" in r_fert.data

    # 6. Disease Detection (honest missing weights behavior)
    img_buf = BytesIO()
    Image.new("RGB", (64, 64), color=(34, 139, 34)).save(img_buf, format="PNG")
    img_buf.seek(0)
    r_dis = client.post(
        "/disease-detection",
        data={"crop_type": "Tomato", "leaf_image": (img_buf, "leaf.png")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert r_dis.status_code == 200
    assert b"Trained Model Unavailable" in r_dis.data

    # 7. Smart Irrigation
    r_irr = client.post(
        "/irrigation",
        data={"crop_name": "rice", "soil_type": "Clay", "temperature": "31", "humidity": "70", "rainfall": "50"},
        follow_redirects=True,
    )
    assert r_irr.status_code == 200
    assert b"Water-Saving Recommendations" in r_irr.data

    # 8. Yield Prediction
    r_yield = client.post(
        "/yield-prediction",
        data={
            "crop": "rice",
            "season": "Kharif",
            "state": "Tamil Nadu",
            "area_hectares": "2.0",
            "annual_rainfall_mm": "950",
            "fertilizer_kg_per_ha": "130",
            "pesticide_kg_per_ha": "1.8",
        },
        follow_redirects=True,
    )
    assert r_yield.status_code == 200
    assert b"Estimated Harvest Output" in r_yield.data

    # 9. Market Prices
    r_mkt = client.get("/market-prices?crop=rice")
    assert r_mkt.status_code == 200
    assert b"Thanjavur Mandi" in r_mkt.data

    # 10. Crop Calendar
    r_cal = client.post(
        "/crop-calendar",
        data={
            "action": "create",
            "crop_name": "maize",
            "field_name": "West Field",
            "sowing_date": "2026-06-15",
            "current_stage": "Land Preparation & Sowing",
            "reminder_note": "Apply basal compost",
        },
        follow_redirects=True,
    )
    assert r_cal.status_code == 200
    assert b"West Field" in r_cal.data

    # 11. Bilingual AI Chatbot (English & Tamil)
    r_chat_en = client.post("/api/assistant", json={"message": "What is ideal soil pH?", "lang": "en"})
    assert r_chat_en.status_code == 200
    assert "6.0" in r_chat_en.get_json()["reply"]

    r_chat_ta = client.post("/api/assistant", json={"message": "மண் pH என்ன?", "lang": "ta"})
    assert r_chat_ta.status_code == 200
    assert "pH" in r_chat_ta.get_json()["reply"]

    # 12. Notifications & Language Switch
    assert client.get("/notifications").status_code == 200
    assert client.get("/set-lang/ta", follow_redirects=True).status_code == 200
    assert client.get("/set-lang/en", follow_redirects=True).status_code == 200

    # 13. All 5 PDF Reports
    assert client.get("/reports").status_code == 200
    for rtype in ("soil", "crop", "fertilizer", "comparison", "history"):
        pdf_resp = client.get(f"/reports/download/{rtype}")
        assert pdf_resp.status_code == 200
        assert pdf_resp.mimetype == "application/pdf"
        assert pdf_resp.data.startswith(b"%PDF")


def test_role_access_and_admin_panel(client):
    # Farmer cannot access admin
    login_as(client, "farmer@smartagri.local", "Farmer@123")
    assert client.get("/admin/").status_code == 403
    client.get("/logout")

    # Admin can access admin panel & manage crops/modules
    login_as(client, "admin@smartagri.local", "Admin@123")
    r_admin = client.get("/admin/")
    assert r_admin.status_code == 200
    assert b"Admin Panel" in r_admin.data or b"Database Engine" in r_admin.data

    r_save_crop = client.post(
        "/admin/crops/save",
        data={
            "crop_name": "sorghum",
            "tamil_name": "சோளம்",
            "category": "Cereal",
            "ideal_soil_types": "Red Loam",
            "ideal_ph_min": "6.0",
            "ideal_ph_max": "7.5",
            "growing_duration_days": "105",
            "estimated_cost_per_hectare_inr": "25000",
            "water_requirement_level": "Low",
            "description": "Drought-resilient millet crop.",
        },
        follow_redirects=True,
    )
    assert r_save_crop.status_code == 200
    assert b"Sorghum" in r_save_crop.data
