from __future__ import annotations

from flask import Blueprint, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user

from app.extensions import db
from app.models import CropDetail, User
from ml.predictor import get_disease_model_status, get_model_metrics

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    metrics = get_model_metrics()
    crop_count = CropDetail.query.count()
    farmer_count = User.query.filter_by(role="farmer").count()
    disease_status = get_disease_model_status()
    return render_template(
        "home.html",
        metrics=metrics,
        crop_count=crop_count,
        farmer_count=farmer_count,
        disease_status=disease_status,
    )


@main_bp.route("/set-lang/<lang>")
def set_language(lang: str):
    chosen = "ta" if lang == "ta" else "en"
    session["lang"] = chosen
    if current_user.is_authenticated:
        current_user.preferred_language = chosen
        db.session.commit()
    next_url = request.referrer or url_for("main.home")
    return redirect(next_url)


@main_bp.route("/health")
def health():
    db_dialect = db.engine.dialect.name
    metrics = get_model_metrics()
    return jsonify(
        {
            "status": "ok",
            "database_engine": db_dialect,
            "crop_model_ready": bool(metrics.get("crop_recommendation")),
            "yield_model_ready": bool(metrics.get("yield_prediction")),
            "disease_model_ready": get_disease_model_status()["ready"],
        }
    )
