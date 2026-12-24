from __future__ import annotations

from datetime import date, datetime, timedelta
from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_login import current_user, login_required

from app.extensions import db
from app.models import (
    CropCalendar,
    CropDetail,
    CropRecommendation,
    FertilizerRecommendation,
    MarketPrice,
    Notification,
    RecommendationHistory,
    SoilRecord,
)
from app.services.chatbot_service import ask_agriculture_assistant
from app.services.pdf_service import (
    generate_crop_comparison_pdf,
    generate_crop_recommendation_pdf,
    generate_fertilizer_pdf,
    generate_history_pdf,
    generate_soil_pdf,
)
from app.utils import create_notification, require_module

market_bp = Blueprint("market", __name__)

CROP_GROWTH_STAGES = [
    "Land Preparation & Sowing",
    "Germination & Seedling",
    "Vegetative / Tillering",
    "Flowering & Pollination",
    "Grain / Fruit Filling",
    "Maturity & Harvesting",
]


@market_bp.route("/market-prices")
@login_required
@require_module("market_prices")
def market_prices():
    available_crops = [
        row[0]
        for row in db.session.query(MarketPrice.crop_name)
        .distinct()
        .order_by(MarketPrice.crop_name.asc())
        .all()
    ]
    selected_crop = request.args.get("crop", "").strip().lower()
    if not selected_crop and available_crops:
        selected_crop = available_crops[0]

    records = (
        MarketPrice.query.filter_by(crop_name=selected_crop)
        .order_by(MarketPrice.price_date.asc())
        .all()
        if selected_crop
        else []
    )
    chart_labels = [r.price_date.strftime("%b %Y") for r in records]
    chart_modal = [r.price_per_quintal_inr for r in records]
    chart_min = [r.min_price_inr or r.price_per_quintal_inr for r in records]
    chart_max = [r.max_price_inr or r.price_per_quintal_inr for r in records]

    latest_all = (
        MarketPrice.query.order_by(MarketPrice.price_date.desc(), MarketPrice.crop_name.asc())
        .limit(24)
        .all()
    )

    return render_template(
        "market/prices.html",
        available_crops=available_crops,
        selected_crop=selected_crop,
        records=records,
        latest_all=latest_all,
        chart_labels=chart_labels,
        chart_modal=chart_modal,
        chart_min=chart_min,
        chart_max=chart_max,
    )


@market_bp.route("/crop-calendar", methods=["GET", "POST"])
@login_required
@require_module("crop_calendar")
def crop_calendar():
    crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()

    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            crop_name = request.form.get("crop_name", "").strip().lower()
            field_name = request.form.get("field_name", "").strip() or "Main Field"
            sowing_str = request.form.get("sowing_date", "")
            reminder_note = request.form.get("reminder_note", "").strip()
            stage = request.form.get("current_stage", CROP_GROWTH_STAGES[0])

            try:
                sowing_dt = datetime.strptime(sowing_str, "%Y-%m-%d").date()
            except ValueError:
                flash("Please provide a valid sowing date.", "danger")
                return redirect(url_for("market.crop_calendar"))

            crop_obj = CropDetail.query.filter_by(crop_name=crop_name).first()
            duration_days = crop_obj.growing_duration_days if crop_obj else 110
            harvest_dt = sowing_dt + timedelta(days=duration_days)

            plan = CropCalendar(
                user_id=current_user.user_id,
                crop_name=crop_name,
                field_name=field_name,
                sowing_date=sowing_dt,
                expected_harvest_date=harvest_dt,
                current_stage=stage,
                reminder_note=reminder_note,
                is_completed=False,
            )
            db.session.add(plan)
            create_notification(
                current_user.user_id,
                f"Crop Calendar Saved: {crop_name.title()}",
                f"Sowing on {sowing_dt}. Expected harvest around {harvest_dt} ({field_name}).",
                category="calendar",
            )
            db.session.commit()
            flash("Crop plan saved to your agricultural calendar.", "success")

        elif action == "update_stage":
            cal_id = request.form.get("calendar_id", type=int)
            plan = CropCalendar.query.filter_by(calendar_id=cal_id, user_id=current_user.user_id).first()
            if plan:
                plan.current_stage = request.form.get("current_stage", plan.current_stage)
                plan.is_completed = bool(request.form.get("is_completed"))
                db.session.commit()
                flash("Crop stage updated.", "success")

        elif action == "delete":
            cal_id = request.form.get("calendar_id", type=int)
            plan = CropCalendar.query.filter_by(calendar_id=cal_id, user_id=current_user.user_id).first()
            if plan:
                db.session.delete(plan)
                db.session.commit()
                flash("Crop calendar entry removed.", "info")

        return redirect(url_for("market.crop_calendar"))

    plans = (
        CropCalendar.query.filter_by(user_id=current_user.user_id)
        .order_by(CropCalendar.is_completed.asc(), CropCalendar.sowing_date.desc())
        .all()
    )
    return render_template(
        "calendar/index.html",
        crops=crops,
        plans=plans,
        stages=CROP_GROWTH_STAGES,
        today=date.today(),
    )


@market_bp.route("/assistant")
@login_required
@require_module("ai_chatbot")
def chatbot_page():
    ai_api_configured = bool(
        current_app.config.get("GEMINI_API_KEY") or current_app.config.get("OPENAI_API_KEY")
    )
    return render_template("assistant/chatbot.html", ai_api_configured=ai_api_configured)


@market_bp.route("/api/assistant", methods=["POST"])
@login_required
def chatbot_api():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    lang = payload.get("lang") or session.get("lang", "en")
    result = ask_agriculture_assistant(
        message=message,
        lang=lang,
        gemini_api_key=current_app.config.get("GEMINI_API_KEY", ""),
        openai_api_key=current_app.config.get("OPENAI_API_KEY", ""),
    )
    return jsonify(result)


@market_bp.route("/notifications")
@login_required
def notifications():
    items = (
        Notification.query.filter_by(user_id=current_user.user_id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return render_template("notifications/index.html", notifications=items)


@market_bp.route("/notifications/read/<int:notification_id>", methods=["POST"])
@login_required
def mark_notification_read(notification_id: int):
    notif = Notification.query.filter_by(
        notification_id=notification_id, user_id=current_user.user_id
    ).first()
    if notif:
        notif.is_read = True
        db.session.commit()
    return redirect(url_for("market.notifications"))


@market_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_notifications_read():
    Notification.query.filter_by(user_id=current_user.user_id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return redirect(url_for("market.notifications"))


@market_bp.route("/reports")
@login_required
@require_module("pdf_reports")
def reports_hub():
    uid = current_user.user_id
    crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()
    counts = {
        "soil": SoilRecord.query.filter_by(user_id=uid).count(),
        "crop": CropRecommendation.query.filter_by(user_id=uid).count(),
        "fertilizer": FertilizerRecommendation.query.filter_by(user_id=uid).count(),
        "history": RecommendationHistory.query.filter_by(user_id=uid).count(),
    }
    return render_template("reports/index.html", counts=counts, crops=crops)


@market_bp.route("/reports/download/<report_type>")
@login_required
@require_module("pdf_reports")
def download_report(report_type: str):
    uid = current_user.user_id
    farmer_name = current_user.full_name

    if report_type == "soil":
        records = SoilRecord.query.filter_by(user_id=uid).order_by(SoilRecord.recorded_at.desc()).all()
        pdf = generate_soil_pdf(farmer_name, records)
        filename = "soil_analysis_report.pdf"
    elif report_type == "crop":
        records = CropRecommendation.query.filter_by(user_id=uid).order_by(CropRecommendation.created_at.desc()).all()
        pdf = generate_crop_recommendation_pdf(farmer_name, records)
        filename = "crop_recommendation_report.pdf"
    elif report_type == "fertilizer":
        records = FertilizerRecommendation.query.filter_by(user_id=uid).order_by(FertilizerRecommendation.created_at.desc()).all()
        pdf = generate_fertilizer_pdf(farmer_name, records)
        filename = "fertilizer_recommendation_report.pdf"
    elif report_type == "comparison":
        crop_names = request.args.getlist("crops") or ["rice", "maize", "chickpea", "cotton"]
        crops = CropDetail.query.filter(CropDetail.crop_name.in_(crop_names)).all()
        pdf = generate_crop_comparison_pdf(farmer_name, crops)
        filename = "crop_comparison_report.pdf"
    elif report_type == "history":
        items = RecommendationHistory.query.filter_by(user_id=uid).order_by(RecommendationHistory.created_at.desc()).all()
        pdf = generate_history_pdf(farmer_name, items)
        filename = "recommendation_history_report.pdf"
    else:
        flash("Unknown report type requested.", "warning")
        return redirect(url_for("market.reports_hub"))

    return send_file(pdf, mimetype="application/pdf", as_attachment=True, download_name=filename)
