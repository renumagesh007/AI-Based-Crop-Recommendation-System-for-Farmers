from __future__ import annotations

import json
from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from app.extensions import db
from app.models import (
    CropCalendar,
    CropRecommendation,
    FertilizerRecommendation,
    Notification,
    RecommendationHistory,
    SoilRecord,
    WeatherRecord,
    YieldPrediction,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    uid = current_user.user_id

    latest_soil = SoilRecord.query.filter_by(user_id=uid).order_by(SoilRecord.recorded_at.desc()).first()
    latest_weather = WeatherRecord.query.filter_by(user_id=uid).order_by(WeatherRecord.recorded_at.desc()).first()
    latest_crop_rec = CropRecommendation.query.filter_by(user_id=uid).order_by(CropRecommendation.created_at.desc()).first()

    crop_rec_count = CropRecommendation.query.filter_by(user_id=uid).count()
    fert_rec_count = FertilizerRecommendation.query.filter_by(user_id=uid).count()
    yield_count = YieldPrediction.query.filter_by(user_id=uid).count()
    soil_count = SoilRecord.query.filter_by(user_id=uid).count()
    total_recommendations = crop_rec_count + fert_rec_count + yield_count

    recent_activities = (
        RecommendationHistory.query.filter_by(user_id=uid)
        .order_by(RecommendationHistory.created_at.desc())
        .limit(8)
        .all()
    )
    upcoming_calendars = (
        CropCalendar.query.filter_by(user_id=uid, is_completed=False)
        .order_by(CropCalendar.expected_harvest_date.asc())
        .limit(4)
        .all()
    )
    unread_notifications = (
        Notification.query.filter_by(user_id=uid, is_read=False)
        .order_by(Notification.created_at.desc())
        .limit(5)
        .all()
    )

    # Chart data: Crop recommendation frequency
    crop_freq_rows = (
        db.session.query(CropRecommendation.predicted_crop, func.count(CropRecommendation.recommendation_id))
        .filter_by(user_id=uid)
        .group_by(CropRecommendation.predicted_crop)
        .order_by(func.count(CropRecommendation.recommendation_id).desc())
        .limit(6)
        .all()
    )

    crop_chart_labels = [row[0].title() for row in crop_freq_rows] or ["No Data"]
    crop_chart_values = [int(row[1]) for row in crop_freq_rows] or [0]

    soil_npk = (
        [latest_soil.nitrogen, latest_soil.phosphorus, latest_soil.potassium]
        if latest_soil
        else [0, 0, 0]
    )

    top_preds = []
    if latest_crop_rec and latest_crop_rec.top_predictions_json:
        try:
            top_preds = json.loads(latest_crop_rec.top_predictions_json)
        except Exception:
            top_preds = []

    return render_template(
        "dashboard/index.html",
        latest_soil=latest_soil,
        latest_weather=latest_weather,
        latest_crop_rec=latest_crop_rec,
        top_preds=top_preds,
        total_recommendations=total_recommendations,
        crop_rec_count=crop_rec_count,
        fert_rec_count=fert_rec_count,
        yield_count=yield_count,
        soil_count=soil_count,
        recent_activities=recent_activities,
        upcoming_calendars=upcoming_calendars,
        unread_notifications=unread_notifications,
        crop_chart_labels=crop_chart_labels,
        crop_chart_values=crop_chart_values,
        soil_npk=soil_npk,
    )
