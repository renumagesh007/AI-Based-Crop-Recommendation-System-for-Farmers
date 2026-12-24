"""
Database Seeding Module
Seeds Crop_Details (22 crops), Market_Prices (sample 6-month trend data),
System_Modules, and default Farmer & Admin accounts if not present.
"""

from __future__ import annotations

from datetime import date, timedelta
from app.extensions import db
from app.models import (
    CropCalendar,
    CropDetail,
    FarmerProfile,
    MarketPrice,
    Notification,
    SystemModule,
    User,
)

CROP_CATALOG = [
    ("rice", "நெல்", "Cereal", "Clay, Clay Loam, Alluvial", 5.5, 7.0, 20.0, 32.0, 150.0, 300.0, "High", "1100 - 1400 mm", 120, "Jun - Jul (Kharif)", "Oct - Nov", 48000, "Staple paddy crop suited to warm humid regions with high water availability."),
    ("maize", "மக்காச்சோளம்", "Cereal", "Loamy, Sandy Loam, Alluvial", 5.8, 7.2, 18.0, 30.0, 60.0, 120.0, "Medium", "500 - 750 mm", 100, "Jun - Jul / Oct", "Sep - Oct / Feb", 34000, "Versatile cereal crop needing well-drained fertile loam and moderate rainfall."),
    ("chickpea", "கொண்டைக்கடலை", "Pulse", "Sandy Loam, Loamy, Black", 6.0, 8.0, 15.0, 26.0, 50.0, 100.0, "Low", "300 - 450 mm", 105, "Oct - Nov (Rabi)", "Feb - Mar", 26000, "Drought-tolerant winter pulse crop that fixes atmospheric nitrogen."),
    ("kidneybeans", "ராஜ்மா / காராமணி", "Pulse", "Loamy, Silt Loam", 5.5, 6.8, 16.0, 26.0, 75.0, 140.0, "Medium", "400 - 550 mm", 95, "Jun - Jul / Oct", "Sep - Oct / Jan", 31000, "High-protein legume requiring cool-to-moderate temperatures and good drainage."),
    ("pigeonpeas", "துவரை", "Pulse", "Red Loam, Black, Sandy Loam", 5.5, 7.5, 22.0, 34.0, 90.0, 180.0, "Low", "450 - 650 mm", 150, "Jun - Jul", "Dec - Jan", 28000, "Deep-rooted hardy pulse crop well suited to semi-arid rainfed farming."),
    ("mothbeans", "நரிப்பயறு", "Pulse", "Sandy, Sandy Loam", 6.0, 7.8, 24.0, 36.0, 30.0, 75.0, "Low", "250 - 350 mm", 80, "Jul", "Oct", 19000, "Extremely drought-resistant pulse ideal for arid and sandy soils."),
    ("mungbean", "பாசிப்பயறு", "Pulse", "Loamy, Sandy Loam", 6.2, 7.5, 25.0, 35.0, 35.0, 80.0, "Low", "300 - 450 mm", 70, "Mar - Apr / Jul", "May - Jun / Sep", 22000, "Short-duration green gram ideal for intercropping and summer rotation."),
    ("blackgram", "உளுந்து", "Pulse", "Clay Loam, Black, Alluvial", 6.0, 7.8, 25.0, 35.0, 50.0, 95.0, "Low", "350 - 450 mm", 80, "Jun - Jul / Jan", "Sep - Oct / Mar", 24000, "Important pulse crop enhancing soil fertility through nitrogen fixation."),
    ("lentil", "மசூர் பருப்பு", "Pulse", "Loamy, Alluvial, Clay Loam", 6.0, 7.5, 18.0, 28.0, 35.0, 75.0, "Low", "300 - 400 mm", 110, "Oct - Nov", "Feb - Mar", 23000, "Cool-season legume suited to light-to-medium textured soils."),
    ("pomegranate", "மாதுளை", "Fruit", "Loamy, Sandy Loam, Calcareous", 5.5, 7.5, 18.0, 30.0, 60.0, 130.0, "Medium", "600 - 850 mm", 180, "Jun - Jul / Jan - Feb", "Dec - Jan / Jul", 95000, "High-value orchard fruit thriving in semi-arid climates with drip irrigation."),
    ("banana", "வாழை", "Fruit", "Rich Loam, Alluvial, Clay Loam", 5.5, 7.0, 22.0, 34.0, 90.0, 180.0, "High", "1200 - 1800 mm", 300, "Year-round / Jun - Sep", "10 - 12 months later", 115000, "Nutrient-intensive tropical fruit requiring consistent moisture and potassium."),
    ("mango", "மாம்பழம்", "Fruit", "Alluvial, Red Loam, Laterite", 5.5, 7.2, 24.0, 36.0, 70.0, 140.0, "Medium", "700 - 1000 mm", 150, "Jul - Aug (Planting)", "Apr - Jun (Fruit)", 75000, "Perennial tropical fruit needing dry flowering weather and warm summers."),
    ("grapes", "திராட்சை", "Fruit", "Sandy Loam, Red Loam", 5.8, 7.2, 18.0, 32.0, 50.0, 100.0, "Medium", "600 - 800 mm", 150, "Oct - Nov (Pruning)", "Feb - Apr", 145000, "Commercial vine crop requiring high phosphorus/potassium and trellising."),
    ("watermelon", "தர்பூசணி", "Fruit", "Sandy, Sandy Loam", 6.0, 7.2, 22.0, 32.0, 35.0, 80.0, "Medium", "400 - 600 mm", 85, "Jan - Mar", "Apr - Jun", 42000, "Warm-season cucurbit thriving in well-drained sandy loam soils."),
    ("muskmelon", "முலாம்பழம்", "Fruit", "Sandy Loam, Loamy", 6.0, 7.0, 24.0, 34.0, 18.0, 50.0, "Low", "350 - 500 mm", 80, "Jan - Mar", "Apr - May", 40000, "Sweet summer melon preferring low rainfall and abundant sunshine."),
    ("apple", "ஆப்பிள்", "Fruit", "Loamy, Hill Soil", 5.5, 6.8, 15.0, 25.0, 80.0, 140.0, "Medium", "700 - 1000 mm", 180, "Dec - Feb (Dormant)", "Aug - Oct", 130000, "Temperate orchard crop requiring winter chilling hours and well-drained soil."),
    ("orange", "ஆரஞ்சு", "Fruit", "Loamy, Sandy Loam", 6.0, 7.5, 18.0, 30.0, 80.0, 140.0, "Medium", "750 - 1000 mm", 240, "Jul - Aug", "Dec - Feb", 85000, "Citrus fruit crop requiring good drainage and balanced micronutrients."),
    ("papaya", "பப்பாளி", "Fruit", "Sandy Loam, Rich Loam", 6.0, 7.2, 25.0, 38.0, 100.0, 200.0, "Medium", "900 - 1200 mm", 270, "Feb - Mar / Jun - Jul", "9 - 10 months later", 78000, "Fast-growing tropical fruit sensitive to waterlogging."),
    ("coconut", "தென்னை", "Plantation", "Coastal Sandy, Red Loam, Alluvial", 5.2, 7.0, 24.0, 33.0, 120.0, 250.0, "High", "1200 - 1600 mm", 365, "Jun - Sep", "Year-round", 68000, "Perennial coastal plantation crop thriving in high humidity and rainfall."),
    ("cotton", "பருத்தி", "Fiber", "Black Soil, Clay Loam, Alluvial", 6.0, 8.0, 21.0, 32.0, 60.0, 120.0, "Medium", "550 - 800 mm", 160, "May - Jul", "Oct - Jan", 52000, "Major commercial fiber crop best suited to deep black cotton soils."),
    ("jute", "சணல்", "Fiber", "Alluvial, Loamy, Clay Loam", 6.0, 7.5, 22.0, 32.0, 130.0, 220.0, "High", "1000 - 1400 mm", 120, "Mar - May", "Jul - Sep", 38000, "Humid-climate bast fiber crop thriving in fertile river alluvial plains."),
    ("coffee", "காபி", "Plantation", "Forest Loam, Laterite", 5.8, 7.0, 20.0, 29.0, 120.0, 220.0, "Medium", "1000 - 1500 mm", 270, "Jun - Aug", "Nov - Feb", 92000, "Shade-grown hill plantation crop requiring rich organic humus."),
]

SYSTEM_MODULES = [
    ("soil_analysis", "Soil Analysis", "NPK, pH, and soil type diagnostics and health scoring."),
    ("weather_analysis", "Weather Analysis", "Live OpenWeatherMap integration & manual/sample weather advisory."),
    ("crop_recommendation", "AI Crop Recommendation", "Random Forest crop prediction using NPK and climate parameters."),
    ("crop_comparison", "Crop Comparison", "Side-by-side comparison of crop requirements, duration, and cost."),
    ("fertilizer_recommendation", "Fertilizer Recommendation", "Rule-based nutrient deficiency detection and fertilizer guidance."),
    ("disease_detection", "Crop Disease Detection", "TensorFlow leaf image classification (when trained model weights exist)."),
    ("smart_irrigation", "Smart Irrigation", "Advisory irrigation and water-saving guidance based on climate & crop."),
    ("yield_prediction", "Crop Yield Prediction", "Random Forest regression for area and input-based yield estimation."),
    ("market_prices", "Market Prices", "Commodity market prices and trend charts."),
    ("crop_calendar", "Crop Calendar", "Sowing-to-harvest stage tracking and farmer reminders."),
    ("ai_chatbot", "AI Agriculture Assistant", "Bilingual English & Tamil chatbot with optional voice input/output."),
    ("pdf_reports", "PDF Reports", "Downloadable PDF reports for soil, crops, fertilizers, and history."),
]

SAMPLE_MARKET_BASE = {
    "rice": (2350, "Thanjavur Mandi", "Tamil Nadu"),
    "maize": (2120, "Salem Regulated Market", "Tamil Nadu"),
    "chickpea": (5400, "Indore Mandi", "Maharashtra"),
    "cotton": (6850, "Coimbatore Cotton Market", "Tamil Nadu"),
    "banana": (1850, "Trichy Banana Mandi", "Tamil Nadu"),
    "mango": (4200, "Krishnagiri Market", "Tamil Nadu"),
    "coconut": (3150, "Pollachi Market", "Tamil Nadu"),
    "coffee": (16200, "Chikmagalur Board", "Karnataka"),
    "mungbean": (7600, "Madurai Grain Mandi", "Tamil Nadu"),
    "blackgram": (7250, "Villupuram Mandi", "Tamil Nadu"),
    "pomegranate": (8400, "Solapur APMC", "Maharashtra"),
    "grapes": (5600, "Nashik APMC", "Maharashtra"),
}


def seed_database() -> None:
    # 1. Seed Crops
    for row in CROP_CATALOG:
        crop_name = row[0]
        if not CropDetail.query.filter_by(crop_name=crop_name).first():
            db.session.add(
                CropDetail(
                    crop_name=row[0],
                    tamil_name=row[1],
                    category=row[2],
                    ideal_soil_types=row[3],
                    ideal_ph_min=row[4],
                    ideal_ph_max=row[5],
                    ideal_temp_min=row[6],
                    ideal_temp_max=row[7],
                    ideal_rainfall_min=row[8],
                    ideal_rainfall_max=row[9],
                    water_requirement_level=row[10],
                    water_requirement_mm=row[11],
                    growing_duration_days=row[12],
                    sowing_season=row[13],
                    harvesting_season=row[14],
                    estimated_cost_per_hectare_inr=row[15],
                    description=row[16],
                )
            )

    # 2. Seed System Modules
    for key, name, desc in SYSTEM_MODULES:
        if not SystemModule.query.filter_by(module_key=key).first():
            db.session.add(
                SystemModule(
                    module_key=key,
                    display_name=name,
                    description=desc,
                    is_enabled=True,
                )
            )

    # 3. Seed Sample Market Prices (6 monthly data points per crop, clearly tagged 'sample')
    if MarketPrice.query.count() == 0:
        today = date.today()
        seasonal_offsets = [-0.06, -0.04, -0.01, 0.02, 0.04, 0.0]
        for crop_name, (base_price, market_name, state) in SAMPLE_MARKET_BASE.items():
            for idx, offset in enumerate(seasonal_offsets):
                p_date = today - timedelta(days=30 * (len(seasonal_offsets) - 1 - idx))
                modal = round(base_price * (1.0 + offset), 2)
                db.session.add(
                    MarketPrice(
                        crop_name=crop_name,
                        market_name=market_name,
                        state=state,
                        price_per_quintal_inr=modal,
                        min_price_inr=round(modal * 0.92, 2),
                        max_price_inr=round(modal * 1.08, 2),
                        price_date=p_date,
                        data_source="sample",
                    )
                )

    # 4. Seed Default Demo Accounts (Admin & Farmer)
    admin = User.query.filter_by(email="admin@smartagri.local").first()
    if not admin:
        admin = User(
            full_name="Agri System Administrator",
            email="admin@smartagri.local",
            role="admin",
            preferred_language="en",
            is_active=True,
        )
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.flush()
        db.session.add(
            FarmerProfile(
                user_id=admin.user_id,
                phone="+91-9000000001",
                state="Tamil Nadu",
                district="Coimbatore",
                village="Agri Tech Center",
                farm_size_hectares=5.0,
                primary_soil_type="Red Loam",
                irrigation_source="Drip Irrigation",
                preferred_crops="rice, cotton",
            )
        )

    farmer = User.query.filter_by(email="farmer@smartagri.local").first()
    if not farmer:
        farmer = User(
            full_name="Karthik Sundaram",
            email="farmer@smartagri.local",
            role="farmer",
            preferred_language="en",
            is_active=True,
        )
        farmer.set_password("Farmer@123")
        db.session.add(farmer)
        db.session.flush()
        db.session.add(
            FarmerProfile(
                user_id=farmer.user_id,
                phone="+91-9876543210",
                state="Tamil Nadu",
                district="Thanjavur",
                village="Orathanadu",
                farm_size_hectares=2.5,
                primary_soil_type="Alluvial",
                irrigation_source="Canal & Borewell",
                preferred_crops="rice, blackgram, banana",
            )
        )
        db.session.add(
            Notification(
                user_id=farmer.user_id,
                title="Welcome to Smart Agriculture Platform",
                message="Start by running a Soil Analysis or AI Crop Recommendation to get personalized farm insights.",
                category="system",
            )
        )
        db.session.add(
            CropCalendar(
                user_id=farmer.user_id,
                crop_name="rice",
                field_name="East Paddy Plot (1.2 ha)",
                sowing_date=date.today() - timedelta(days=25),
                expected_harvest_date=date.today() + timedelta(days=95),
                current_stage="Vegetative / Tillering",
                reminder_note="Check standing water depth and scout for leaf folder.",
                is_completed=False,
            )
        )

    db.session.commit()
