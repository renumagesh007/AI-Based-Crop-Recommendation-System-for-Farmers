from __future__ import annotations

from pathlib import Path
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
import pandas as pd
from sqlalchemy import func

from app.extensions import db
from app.models import (
    CropDetail,
    CropRecommendation,
    DiseaseDetectionRecord,
    FertilizerRecommendation,
    SoilRecord,
    SystemModule,
    User,
    YieldPrediction,
)
from app.utils import admin_required
from ml.predictor import get_disease_model_status, get_model_metrics, reload_models
from ml.train_models import train_all_models

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@login_required
@admin_required
def dashboard():
    stats = {
        "total_users": User.query.count(),
        "total_farmers": User.query.filter_by(role="farmer").count(),
        "total_crops": CropDetail.query.count(),
        "total_soil_records": SoilRecord.query.count(),
        "total_crop_recs": CropRecommendation.query.count(),
        "total_fert_recs": FertilizerRecommendation.query.count(),
        "total_yield_preds": YieldPrediction.query.count(),
        "total_disease_scans": DiseaseDetectionRecord.query.count(),
    }

    top_crops_rows = (
        db.session.query(CropRecommendation.predicted_crop, func.count(CropRecommendation.recommendation_id))
        .group_by(CropRecommendation.predicted_crop)
        .order_by(func.count(CropRecommendation.recommendation_id).desc())
        .limit(8)
        .all()
    )
    chart_labels = [r[0].title() for r in top_crops_rows] or ["No Predictions"]
    chart_values = [int(r[1]) for r in top_crops_rows] or [0]

    recent_recs = (
        CropRecommendation.query.order_by(CropRecommendation.created_at.desc()).limit(10).all()
    )
    users = User.query.order_by(User.created_at.desc()).all()
    crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()
    modules = SystemModule.query.order_by(SystemModule.module_id.asc()).all()
    metrics = get_model_metrics()
    disease_status = get_disease_model_status()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        chart_labels=chart_labels,
        chart_values=chart_values,
        recent_recs=recent_recs,
        users=users,
        crops=crops,
        modules=modules,
        metrics=metrics,
        disease_status=disease_status,
        db_engine=db.engine.dialect.name,
    )


@admin_bp.route("/users/toggle/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def toggle_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "warning")
    elif user.user_id == current_user.user_id:
        flash("You cannot deactivate your own admin account.", "warning")
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash(f"Updated account status for {user.email}.", "success")
    return redirect(url_for("admin.dashboard") + "#users-tab")


@admin_bp.route("/crops/save", methods=["POST"])
@login_required
@admin_required
def save_crop():
    crop_name = request.form.get("crop_name", "").strip().lower()
    if not crop_name:
        flash("Crop name is required.", "danger")
        return redirect(url_for("admin.dashboard") + "#crops-tab")

    crop = CropDetail.query.filter_by(crop_name=crop_name).first()
    if not crop:
        crop = CropDetail(crop_name=crop_name)
        db.session.add(crop)

    crop.tamil_name = request.form.get("tamil_name", "").strip()
    crop.category = request.form.get("category", "Cereal").strip()
    crop.ideal_soil_types = request.form.get("ideal_soil_types", "Loamy").strip()
    crop.ideal_ph_min = float(request.form.get("ideal_ph_min", 6.0))
    crop.ideal_ph_max = float(request.form.get("ideal_ph_max", 7.5))
    crop.ideal_temp_min = float(request.form.get("ideal_temp_min", 20.0))
    crop.ideal_temp_max = float(request.form.get("ideal_temp_max", 32.0))
    crop.ideal_rainfall_min = float(request.form.get("ideal_rainfall_min", 50.0))
    crop.ideal_rainfall_max = float(request.form.get("ideal_rainfall_max", 150.0))
    crop.water_requirement_level = request.form.get("water_requirement_level", "Medium")
    crop.growing_duration_days = int(request.form.get("growing_duration_days", 100))
    crop.estimated_cost_per_hectare_inr = int(request.form.get("estimated_cost_per_hectare_inr", 35000))
    crop.description = request.form.get("description", "").strip()
    db.session.commit()
    flash(f"Saved crop details for {crop_name.title()}.", "success")
    return redirect(url_for("admin.dashboard") + "#crops-tab")


@admin_bp.route("/crops/delete/<int:crop_id>", methods=["POST"])
@login_required
@admin_required
def delete_crop(crop_id: int):
    crop = db.session.get(CropDetail, crop_id)
    if crop:
        db.session.delete(crop)
        db.session.commit()
        flash("Crop entry deleted.", "info")
    return redirect(url_for("admin.dashboard") + "#crops-tab")


@admin_bp.route("/modules/toggle/<int:module_id>", methods=["POST"])
@login_required
@admin_required
def toggle_module(module_id: int):
    mod = db.session.get(SystemModule, module_id)
    if mod:
        mod.is_enabled = not mod.is_enabled
        db.session.commit()
        flash(f"{mod.display_name} is now {'enabled' if mod.is_enabled else 'disabled'}.", "success")
    return redirect(url_for("admin.dashboard") + "#modules-tab")


@admin_bp.route("/datasets/retrain", methods=["POST"])
@login_required
@admin_required
def retrain_models():
    dataset_type = request.form.get("dataset_type", "both")
    file = request.files.get("dataset_file")
    datasets_dir = Path(current_app.config["DATASETS_DIR"])

    try:
        if file and file.filename:
            if not file.filename.lower().endswith(".csv"):
                flash("Uploaded dataset must be a CSV file.", "danger")
                return redirect(url_for("admin.dashboard") + "#datasets-tab")
            target_name = "crop_yield.csv" if dataset_type == "yield" else "crop_recommendation.csv"
            target_path = datasets_dir / target_name
            df = pd.read_csv(file)
            df.to_csv(target_path, index=False)
            flash(f"Uploaded new dataset ({len(df)} rows) to {target_name}.", "info")

        train_all_models()
        reload_models()
        flash("Machine Learning models retrained and reloaded successfully!", "success")
    except Exception as exc:
        flash(f"Retraining failed: {exc}", "danger")

    return redirect(url_for("admin.dashboard") + "#datasets-tab")
