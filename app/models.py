from __future__ import annotations

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="farmer", index=True)
    preferred_language = db.Column(db.String(5), nullable=False, default="en")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    profile = db.relationship("FarmerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    soil_records = db.relationship("SoilRecord", back_populates="user", cascade="all, delete-orphan")
    weather_records = db.relationship("WeatherRecord", back_populates="user", cascade="all, delete-orphan")
    crop_recommendations = db.relationship("CropRecommendation", back_populates="user", cascade="all, delete-orphan")
    fertilizer_recommendations = db.relationship("FertilizerRecommendation", back_populates="user", cascade="all, delete-orphan")
    disease_records = db.relationship("DiseaseDetectionRecord", back_populates="user", cascade="all, delete-orphan")
    yield_predictions = db.relationship("YieldPrediction", back_populates="user", cascade="all, delete-orphan")
    crop_calendars = db.relationship("CropCalendar", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    history_items = db.relationship("RecommendationHistory", back_populates="user", cascade="all, delete-orphan")

    def get_id(self) -> str:
        return str(self.user_id)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


class FarmerProfile(db.Model):
    __tablename__ = "farmer_profiles"

    profile_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True)
    phone = db.Column(db.String(25))
    state = db.Column(db.String(80))
    district = db.Column(db.String(80))
    village = db.Column(db.String(100))
    farm_size_hectares = db.Column(db.Float, default=1.0)
    primary_soil_type = db.Column(db.String(50))
    irrigation_source = db.Column(db.String(60))
    preferred_crops = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship("User", back_populates="profile")


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    token_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    token = db.Column(db.String(128), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)


class SoilRecord(db.Model):
    __tablename__ = "soil_records"

    soil_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    nitrogen = db.Column(db.Float, nullable=False)
    phosphorus = db.Column(db.Float, nullable=False)
    potassium = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)
    soil_type = db.Column(db.String(50), nullable=False)
    soil_health_score = db.Column(db.Float)
    health_status = db.Column(db.String(40))
    suitability_notes = db.Column(db.Text)
    recorded_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="soil_records")


class WeatherRecord(db.Model):
    __tablename__ = "weather_records"

    weather_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    location_name = db.Column(db.String(120), nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    rainfall = db.Column(db.Float, nullable=False)
    weather_condition = db.Column(db.String(80))
    data_source = db.Column(db.String(20), nullable=False, default="manual")
    advisory_summary = db.Column(db.Text)
    recorded_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="weather_records")


class CropDetail(db.Model):
    __tablename__ = "crop_details"

    crop_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    crop_name = db.Column(db.String(80), nullable=False, unique=True)
    tamil_name = db.Column(db.String(120))
    category = db.Column(db.String(60), nullable=False)
    ideal_soil_types = db.Column(db.String(150), nullable=False)
    ideal_ph_min = db.Column(db.Float, nullable=False)
    ideal_ph_max = db.Column(db.Float, nullable=False)
    ideal_temp_min = db.Column(db.Float, nullable=False)
    ideal_temp_max = db.Column(db.Float, nullable=False)
    ideal_rainfall_min = db.Column(db.Float, nullable=False)
    ideal_rainfall_max = db.Column(db.Float, nullable=False)
    water_requirement_level = db.Column(db.String(20), nullable=False, default="Medium")
    water_requirement_mm = db.Column(db.String(60))
    growing_duration_days = db.Column(db.Integer, nullable=False)
    sowing_season = db.Column(db.String(100))
    harvesting_season = db.Column(db.String(100))
    estimated_cost_per_hectare_inr = db.Column(db.Integer)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)


class CropRecommendation(db.Model):
    __tablename__ = "crop_recommendations"

    recommendation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    soil_id = db.Column(db.Integer, db.ForeignKey("soil_records.soil_id", ondelete="SET NULL"), nullable=True)
    weather_id = db.Column(db.Integer, db.ForeignKey("weather_records.weather_id", ondelete="SET NULL"), nullable=True)
    nitrogen = db.Column(db.Float, nullable=False)
    phosphorus = db.Column(db.Float, nullable=False)
    potassium = db.Column(db.Float, nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)
    rainfall = db.Column(db.Float, nullable=False)
    predicted_crop = db.Column(db.String(80), nullable=False)
    confidence_score = db.Column(db.Float, nullable=False)
    top_predictions_json = db.Column(db.Text)
    model_name = db.Column(db.String(80), nullable=False, default="RandomForestClassifier")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="crop_recommendations")


class FertilizerRecommendation(db.Model):
    __tablename__ = "fertilizer_recommendations"

    fert_rec_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    soil_id = db.Column(db.Integer, db.ForeignKey("soil_records.soil_id", ondelete="SET NULL"), nullable=True)
    crop_name = db.Column(db.String(80))
    nitrogen = db.Column(db.Float, nullable=False)
    phosphorus = db.Column(db.Float, nullable=False)
    potassium = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)
    deficiencies_detected = db.Column(db.String(255), nullable=False)
    recommended_fertilizers = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="fertilizer_recommendations")


class DiseaseDetectionRecord(db.Model):
    __tablename__ = "disease_detection_records"

    detection_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    crop_type = db.Column(db.String(80))
    image_filename = db.Column(db.String(255), nullable=False)
    model_available = db.Column(db.Boolean, nullable=False, default=False)
    detected_disease = db.Column(db.String(150))
    confidence_score = db.Column(db.Float)
    preventive_guidance = db.Column(db.Text)
    status_message = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="disease_records")


class YieldPrediction(db.Model):
    __tablename__ = "yield_predictions"

    yield_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=False)
    season = db.Column(db.String(50), nullable=False)
    state_region = db.Column(db.String(80), nullable=False)
    area_hectares = db.Column(db.Float, nullable=False)
    annual_rainfall_mm = db.Column(db.Float, nullable=False)
    fertilizer_kg_per_ha = db.Column(db.Float, nullable=False)
    pesticide_kg_per_ha = db.Column(db.Float, nullable=False)
    predicted_yield_t_per_ha = db.Column(db.Float, nullable=False)
    estimated_total_tonnes = db.Column(db.Float, nullable=False)
    model_name = db.Column(db.String(80), nullable=False, default="RandomForestRegressor")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="yield_predictions")


class MarketPrice(db.Model):
    __tablename__ = "market_prices"

    price_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    crop_name = db.Column(db.String(80), nullable=False, index=True)
    market_name = db.Column(db.String(120), nullable=False)
    state = db.Column(db.String(80), nullable=False)
    price_per_quintal_inr = db.Column(db.Float, nullable=False)
    min_price_inr = db.Column(db.Float)
    max_price_inr = db.Column(db.Float)
    price_date = db.Column(db.Date, nullable=False, index=True)
    data_source = db.Column(db.String(20), nullable=False, default="sample")


class CropCalendar(db.Model):
    __tablename__ = "crop_calendar"

    calendar_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    crop_name = db.Column(db.String(80), nullable=False)
    field_name = db.Column(db.String(100), nullable=False)
    sowing_date = db.Column(db.Date, nullable=False)
    expected_harvest_date = db.Column(db.Date, nullable=False)
    current_stage = db.Column(db.String(80), nullable=False, default="Land Preparation & Sowing")
    reminder_note = db.Column(db.String(255))
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="crop_calendars")


class Notification(db.Model):
    __tablename__ = "notifications"

    notification_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False, default="system")
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="notifications")


class RecommendationHistory(db.Model):
    __tablename__ = "recommendation_history"

    history_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    module_name = db.Column(db.String(80), nullable=False)
    summary_title = db.Column(db.String(150), nullable=False)
    input_summary = db.Column(db.Text)
    output_summary = db.Column(db.Text, nullable=False)
    reference_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="history_items")


class SystemModule(db.Model):
    __tablename__ = "system_modules"

    module_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    module_key = db.Column(db.String(60), nullable=False, unique=True)
    display_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))
    is_enabled = db.Column(db.Boolean, nullable=False, default=True)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)
