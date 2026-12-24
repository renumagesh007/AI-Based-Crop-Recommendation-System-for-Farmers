from __future__ import annotations

import json
from pathlib import Path
import uuid
from flask import Blueprint, current_app, flash, render_template, request
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import (
    CropDetail,
    CropRecommendation,
    DiseaseDetectionRecord,
    FertilizerRecommendation,
    SoilRecord,
    WeatherRecord,
    YieldPrediction,
)
from app.services.fertilizer_service import AGRICULTURAL_DISCLAIMER, recommend_fertilizer
from app.services.irrigation_service import analyze_irrigation_needs
from app.services.soil_service import VALID_SOIL_TYPES, analyze_soil, validate_soil_inputs
from app.services.weather_service import (
    SAMPLE_REGIONAL_WEATHER,
    fetch_live_weather,
    generate_weather_advisory,
    validate_weather_inputs,
)
from app.utils import create_notification, log_history, require_module, safe_float
from ml.predictor import (
    get_disease_model_status,
    get_model_metrics,
    predict_crop,
    predict_leaf_disease,
    predict_yield,
)

agriculture_bp = Blueprint("agriculture", __name__)


@agriculture_bp.route("/soil", methods=["GET", "POST"])
@login_required
@require_module("soil_analysis")
def soil_analysis():
    result = None
    if request.method == "POST":
        n, e1 = safe_float(request.form.get("nitrogen"), "Nitrogen")
        p, e2 = safe_float(request.form.get("phosphorus"), "Phosphorus")
        k, e3 = safe_float(request.form.get("potassium"), "Potassium")
        ph, e4 = safe_float(request.form.get("ph"), "Soil pH")
        soil_type = request.form.get("soil_type", "").strip()

        errors = [e for e in (e1, e2, e3, e4) if e]
        if not errors:
            errors.extend(validate_soil_inputs(n, p, k, ph, soil_type))

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            analysis = analyze_soil(n, p, k, ph, soil_type)
            rec = SoilRecord(
                user_id=current_user.user_id,
                nitrogen=n,
                phosphorus=p,
                potassium=k,
                ph=ph,
                soil_type=soil_type,
                soil_health_score=analysis["soil_health_score"],
                health_status=analysis["health_status"],
                suitability_notes=analysis["suitability_notes"],
            )
            db.session.add(rec)
            db.session.flush()
            log_history(
                current_user.user_id,
                "Soil Analysis",
                f"Soil Health: {analysis['health_status']} ({analysis['soil_health_score']}/100)",
                f"N:{n}, P:{p}, K:{k}, pH:{ph}, Type:{soil_type}",
                analysis["suitability_notes"][:180],
                rec.soil_id,
            )
            db.session.commit()
            result = {"record": rec, "analysis": analysis}
            flash("Soil analysis completed and saved to your farm history.", "success")

    history = (
        SoilRecord.query.filter_by(user_id=current_user.user_id)
        .order_by(SoilRecord.recorded_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "agriculture/soil.html",
        soil_types=VALID_SOIL_TYPES,
        result=result,
        history=history,
    )


@agriculture_bp.route("/weather", methods=["GET", "POST"])
@login_required
@require_module("weather_analysis")
def weather_analysis():
    api_configured = bool(current_app.config.get("OPENWEATHER_API_KEY"))
    result = None

    if request.method == "POST":
        action = request.form.get("action", "manual")
        location_name = request.form.get("location_name", "").strip() or "My Farm"

        if action == "live_api":
            city = request.form.get("city", "").strip()
            if not city:
                flash("Please enter a city or district name to query the weather API.", "warning")
            else:
                live = fetch_live_weather(city, current_app.config.get("OPENWEATHER_API_KEY", ""))
                if not live["success"]:
                    flash(live["error"], "warning")
                else:
                    # Allow user seasonal rainfall override if live rain is 0
                    seasonal_rain, _ = safe_float(request.form.get("seasonal_rainfall"), "Rainfall")
                    rain_val = seasonal_rain if (seasonal_rain is not None and seasonal_rain > 0 and live["rainfall"] == 0) else live["rainfall"]
                    advisory = generate_weather_advisory(live["temperature"], live["humidity"], rain_val)
                    rec = WeatherRecord(
                        user_id=current_user.user_id,
                        location_name=live["location_name"],
                        temperature=live["temperature"],
                        humidity=live["humidity"],
                        rainfall=rain_val,
                        weather_condition=live["weather_condition"],
                        data_source="live_api",
                        advisory_summary=advisory["advisory_summary"],
                    )
                    db.session.add(rec)
                    for alert_title, alert_msg in advisory["alerts"]:
                        create_notification(current_user.user_id, alert_title, alert_msg, category="weather")
                    db.session.flush()
                    log_history(
                        current_user.user_id,
                        "Weather Analysis",
                        f"Live Weather: {live['location_name']}",
                        f"Temp:{live['temperature']}°C, Hum:{live['humidity']}%, Rain:{rain_val}mm",
                        advisory["advisory_summary"][:180],
                        rec.weather_id,
                    )
                    db.session.commit()
                    result = {"record": rec, "advisory": advisory}
                    flash("Live weather data fetched and analyzed.", "success")
        else:
            sample_key = request.form.get("sample_region", "")
            if action == "sample" and sample_key in SAMPLE_REGIONAL_WEATHER:
                sample = SAMPLE_REGIONAL_WEATHER[sample_key]
                location_name = sample_key
                temp, hum, rain = sample["temperature"], sample["humidity"], sample["rainfall"]
                condition = sample["condition"]
                source = "sample"
                errors = []
            else:
                temp, e1 = safe_float(request.form.get("temperature"), "Temperature")
                hum, e2 = safe_float(request.form.get("humidity"), "Humidity")
                rain, e3 = safe_float(request.form.get("rainfall"), "Rainfall")
                condition = request.form.get("weather_condition", "Manual Input").strip() or "Manual Input"
                source = "manual"
                errors = [e for e in (e1, e2, e3) if e]
                if not errors:
                    errors.extend(validate_weather_inputs(temp, hum, rain))

            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                advisory = generate_weather_advisory(temp, hum, rain)
                rec = WeatherRecord(
                    user_id=current_user.user_id,
                    location_name=location_name,
                    temperature=temp,
                    humidity=hum,
                    rainfall=rain,
                    weather_condition=condition,
                    data_source=source,
                    advisory_summary=advisory["advisory_summary"],
                )
                db.session.add(rec)
                for alert_title, alert_msg in advisory["alerts"]:
                    create_notification(current_user.user_id, alert_title, alert_msg, category="weather")
                db.session.flush()
                log_history(
                    current_user.user_id,
                    "Weather Analysis",
                    f"Weather ({source}): {location_name}",
                    f"Temp:{temp}°C, Hum:{hum}%, Rain:{rain}mm",
                    advisory["advisory_summary"][:180],
                    rec.weather_id,
                )
                db.session.commit()
                result = {"record": rec, "advisory": advisory}
                flash("Weather analysis recorded successfully.", "success")

    history = (
        WeatherRecord.query.filter_by(user_id=current_user.user_id)
        .order_by(WeatherRecord.recorded_at.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "agriculture/weather.html",
        api_configured=api_configured,
        sample_regions=SAMPLE_REGIONAL_WEATHER,
        result=result,
        history=history,
    )


@agriculture_bp.route("/crop-recommendation", methods=["GET", "POST"])
@login_required
@require_module("crop_recommendation")
def crop_recommendation():
    latest_soil = SoilRecord.query.filter_by(user_id=current_user.user_id).order_by(SoilRecord.recorded_at.desc()).first()
    latest_weather = WeatherRecord.query.filter_by(user_id=current_user.user_id).order_by(WeatherRecord.recorded_at.desc()).first()
    metrics = get_model_metrics().get("crop_recommendation", {})

    prediction_result = None
    recommended_crop_detail = None

    if request.method == "POST":
        n, e1 = safe_float(request.form.get("nitrogen"), "Nitrogen")
        p, e2 = safe_float(request.form.get("phosphorus"), "Phosphorus")
        k, e3 = safe_float(request.form.get("potassium"), "Potassium")
        temp, e4 = safe_float(request.form.get("temperature"), "Temperature")
        hum, e5 = safe_float(request.form.get("humidity"), "Humidity")
        ph, e6 = safe_float(request.form.get("ph"), "Soil pH")
        rain, e7 = safe_float(request.form.get("rainfall"), "Rainfall")

        errors = [e for e in (e1, e2, e3, e4, e5, e6, e7) if e]
        if not errors:
            if not (0 <= n <= 300 and 0 <= p <= 300 and 0 <= k <= 400):
                errors.append("NPK values must be within realistic agronomic bounds (N/P: 0-300, K: 0-400).")
            if not (3.0 <= ph <= 10.0):
                errors.append("Soil pH must be between 3.0 and 10.0.")
            if not (-5 <= temp <= 55 and 5 <= hum <= 100 and 0 <= rain <= 3000):
                errors.append("Climate inputs out of valid range.")

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            pred = predict_crop(n, p, k, temp, hum, ph, rain, top_n=5)
            rec = CropRecommendation(
                user_id=current_user.user_id,
                soil_id=latest_soil.soil_id if latest_soil else None,
                weather_id=latest_weather.weather_id if latest_weather else None,
                nitrogen=n,
                phosphorus=p,
                potassium=k,
                temperature=temp,
                humidity=hum,
                ph=ph,
                rainfall=rain,
                predicted_crop=pred["predicted_crop"],
                confidence_score=pred["confidence"],
                top_predictions_json=json.dumps(pred["top_predictions"]),
                model_name=pred["model_name"],
            )
            db.session.add(rec)
            db.session.flush()
            create_notification(
                current_user.user_id,
                f"AI Crop Recommendation: {pred['predicted_crop'].title()}",
                f"Random Forest recommended {pred['predicted_crop'].title()} with {pred['confidence']}% model probability.",
                category="recommendation",
            )
            log_history(
                current_user.user_id,
                "AI Crop Recommendation",
                f"Top Crop: {pred['predicted_crop'].title()} ({pred['confidence']}%)",
                f"N:{n}, P:{p}, K:{k}, T:{temp}°C, H:{hum}%, pH:{ph}, R:{rain}mm",
                ", ".join(f"{t['crop'].title()} ({t['confidence']}%)" for t in pred["top_predictions"][:3]),
                rec.recommendation_id,
            )
            db.session.commit()
            prediction_result = pred
            recommended_crop_detail = CropDetail.query.filter_by(crop_name=pred["predicted_crop"]).first()
            flash(f"AI Prediction complete: {pred['predicted_crop'].title()} is the top recommended crop.", "success")

    history = (
        CropRecommendation.query.filter_by(user_id=current_user.user_id)
        .order_by(CropRecommendation.created_at.desc())
        .limit(8)
        .all()
    )
    return render_template(
        "agriculture/crop_recommendation.html",
        latest_soil=latest_soil,
        latest_weather=latest_weather,
        metrics=metrics,
        prediction=prediction_result,
        crop_detail=recommended_crop_detail,
        history=history,
    )


@agriculture_bp.route("/crop-comparison", methods=["GET", "POST"])
@login_required
@require_module("crop_comparison")
def crop_comparison():
    all_crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()
    selected_names = request.form.getlist("crops") if request.method == "POST" else request.args.getlist("crops")
    if not selected_names:
        selected_names = ["rice", "maize", "chickpea", "cotton"]

    selected_crops = CropDetail.query.filter(CropDetail.crop_name.in_(selected_names)).all()
    return render_template(
        "agriculture/crop_comparison.html",
        all_crops=all_crops,
        selected_crops=selected_crops,
        selected_names=selected_names,
    )


@agriculture_bp.route("/fertilizer", methods=["GET", "POST"])
@login_required
@require_module("fertilizer_recommendation")
def fertilizer_recommendation():
    latest_soil = SoilRecord.query.filter_by(user_id=current_user.user_id).order_by(SoilRecord.recorded_at.desc()).first()
    crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()
    result = None

    if request.method == "POST":
        n, e1 = safe_float(request.form.get("nitrogen"), "Nitrogen")
        p, e2 = safe_float(request.form.get("phosphorus"), "Phosphorus")
        k, e3 = safe_float(request.form.get("potassium"), "Potassium")
        ph, e4 = safe_float(request.form.get("ph"), "Soil pH")
        crop_name = request.form.get("crop_name", "").strip()

        errors = [e for e in (e1, e2, e3, e4) if e]
        if not errors and not (0 <= n <= 300 and 0 <= p <= 300 and 0 <= k <= 400 and 3.0 <= ph <= 10.0):
            errors.append("Input values are outside valid agricultural bounds.")

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            fert = recommend_fertilizer(n, p, k, ph, crop_name or None)
            rec = FertilizerRecommendation(
                user_id=current_user.user_id,
                soil_id=latest_soil.soil_id if latest_soil else None,
                crop_name=crop_name or "General",
                nitrogen=n,
                phosphorus=p,
                potassium=k,
                ph=ph,
                deficiencies_detected=fert["deficiencies_detected"],
                recommended_fertilizers=fert["recommended_fertilizers"],
                explanation=fert["explanation"],
            )
            db.session.add(rec)
            db.session.flush()
            log_history(
                current_user.user_id,
                "Fertilizer Advisor",
                f"Deficiency Check ({crop_name or 'General'})",
                f"N:{n}, P:{p}, K:{k}, pH:{ph}",
                fert["deficiencies_detected"],
                rec.fert_rec_id,
            )
            db.session.commit()
            result = fert
            flash("Fertilizer recommendation generated.", "success")

    history = (
        FertilizerRecommendation.query.filter_by(user_id=current_user.user_id)
        .order_by(FertilizerRecommendation.created_at.desc())
        .limit(8)
        .all()
    )
    return render_template(
        "agriculture/fertilizer.html",
        latest_soil=latest_soil,
        crops=crops,
        result=result,
        disclaimer=AGRICULTURAL_DISCLAIMER,
        history=history,
    )


@agriculture_bp.route("/disease-detection", methods=["GET", "POST"])
@login_required
@require_module("disease_detection")
def disease_detection():
    model_status = get_disease_model_status()
    result = None

    if request.method == "POST":
        crop_type = request.form.get("crop_type", "").strip() or "Unknown Crop"
        file = request.files.get("leaf_image")
        if not file or not file.filename:
            flash("Please select a leaf image file to upload.", "warning")
        else:
            ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
                flash("Unsupported image format. Please upload PNG, JPG, JPEG, or WEBP.", "danger")
            else:
                upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
                upload_dir.mkdir(parents=True, exist_ok=True)
                unique_name = f"{current_user.user_id}_{uuid.uuid4().hex[:10]}_{secure_filename(file.filename)}"
                save_path = upload_dir / unique_name
                file.save(save_path)

                pred = predict_leaf_disease(save_path)
                rec = DiseaseDetectionRecord(
                    user_id=current_user.user_id,
                    crop_type=crop_type,
                    image_filename=unique_name,
                    model_available=pred["model_available"],
                    detected_disease=pred["detected_disease"],
                    confidence_score=pred["confidence"],
                    preventive_guidance=pred["preventive_guidance"],
                    status_message=pred["status_message"],
                )
                db.session.add(rec)
                db.session.flush()
                log_history(
                    current_user.user_id,
                    "Disease Detection",
                    f"Leaf Scan ({crop_type})",
                    unique_name,
                    pred["detected_disease"] or "Model weights unavailable (image saved)",
                    rec.detection_id,
                )
                db.session.commit()
                result = {"record": rec, "prediction": pred}
                if pred["model_available"]:
                    flash("Leaf disease analysis completed.", "success")
                else:
                    flash("Image uploaded and saved. Trained disease model weights are not installed yet.", "info")

    history = (
        DiseaseDetectionRecord.query.filter_by(user_id=current_user.user_id)
        .order_by(DiseaseDetectionRecord.created_at.desc())
        .limit(8)
        .all()
    )
    return render_template(
        "agriculture/disease.html",
        model_status=model_status,
        result=result,
        history=history,
    )


@agriculture_bp.route("/irrigation", methods=["GET", "POST"])
@login_required
@require_module("smart_irrigation")
def smart_irrigation():
    crops = CropDetail.query.order_by(CropDetail.crop_name.asc()).all()
    latest_weather = WeatherRecord.query.filter_by(user_id=current_user.user_id).order_by(WeatherRecord.recorded_at.desc()).first()
    result = None

    if request.method == "POST":
        crop_name = request.form.get("crop_name", "rice").strip().lower()
        soil_type = request.form.get("soil_type", "Loamy").strip()
        temp, e1 = safe_float(request.form.get("temperature"), "Temperature")
        hum, e2 = safe_float(request.form.get("humidity"), "Humidity")
        rain, e3 = safe_float(request.form.get("rainfall"), "Rainfall")

        errors = [e for e in (e1, e2, e3) if e]
        if not errors:
            errors.extend(validate_weather_inputs(temp, hum, rain))

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            crop_obj = CropDetail.query.filter_by(crop_name=crop_name).first()
            water_level = crop_obj.water_requirement_level if crop_obj else "Medium"
            water_mm = crop_obj.water_requirement_mm if crop_obj else "500 - 800 mm"
            result = analyze_irrigation_needs(
                crop_name=crop_name,
                water_level=water_level,
                water_mm_range=water_mm,
                temperature=temp,
                humidity=hum,
                rainfall=rain,
                soil_type=soil_type,
            )
            log_history(
                current_user.user_id,
                "Smart Irrigation",
                f"Irrigation Plan: {crop_name.title()}",
                f"T:{temp}°C, H:{hum}%, R:{rain}mm, Soil:{soil_type}",
                f"{result['recommendation_status']} (Every ~{result['suggested_interval_days']} days)",
            )
            db.session.commit()
            flash("Smart irrigation advisory generated.", "success")

    return render_template(
        "agriculture/irrigation.html",
        crops=crops,
        soil_types=VALID_SOIL_TYPES,
        latest_weather=latest_weather,
        result=result,
    )


@agriculture_bp.route("/yield-prediction", methods=["GET", "POST"])
@login_required
@require_module("yield_prediction")
def yield_prediction():
    metrics = get_model_metrics().get("yield_prediction", {})
    crops_list = metrics.get("crops_supported") or ["rice", "maize", "cotton", "chickpea", "banana"]
    seasons_list = metrics.get("seasons_supported") or ["Kharif", "Rabi", "Summer", "Whole Year"]
    states_list = metrics.get("states_supported") or ["Tamil Nadu", "Punjab", "Maharashtra", "Karnataka"]

    result = None
    if request.method == "POST":
        crop = request.form.get("crop", "rice").strip().lower()
        season = request.form.get("season", "Kharif").strip()
        state = request.form.get("state", "Tamil Nadu").strip()
        area, e1 = safe_float(request.form.get("area_hectares"), "Area (hectares)")
        rain, e2 = safe_float(request.form.get("annual_rainfall_mm"), "Annual Rainfall")
        fert, e3 = safe_float(request.form.get("fertilizer_kg_per_ha"), "Fertilizer")
        pest, e4 = safe_float(request.form.get("pesticide_kg_per_ha"), "Pesticide")

        errors = [e for e in (e1, e2, e3, e4) if e]
        if not errors:
            if area <= 0 or area > 10000:
                errors.append("Area must be between 0.01 and 10,000 hectares.")
            if rain < 0 or fert < 0 or pest < 0:
                errors.append("Rainfall, fertilizer, and pesticide inputs cannot be negative.")

        if errors:
            for err in errors:
                flash(err, "danger")
        else:
            pred = predict_yield(crop, season, state, area, rain, fert, pest)
            rec = YieldPrediction(
                user_id=current_user.user_id,
                crop_name=crop,
                season=season,
                state_region=state,
                area_hectares=area,
                annual_rainfall_mm=rain,
                fertilizer_kg_per_ha=fert,
                pesticide_kg_per_ha=pest,
                predicted_yield_t_per_ha=pred["predicted_yield_t_per_ha"],
                estimated_total_tonnes=pred["estimated_total_tonnes"],
                model_name=pred["model_name"],
            )
            db.session.add(rec)
            db.session.flush()
            log_history(
                current_user.user_id,
                "Yield Prediction",
                f"Estimated Yield: {crop.title()}",
                f"Area:{area}ha, Season:{season}, Rain:{rain}mm",
                f"{pred['predicted_yield_t_per_ha']} t/ha (Total ~{pred['estimated_total_tonnes']} tonnes)",
                rec.yield_id,
            )
            db.session.commit()
            result = {"record": rec, "prediction": pred}
            flash("Yield estimate calculated using Random Forest Regressor.", "success")

    history = (
        YieldPrediction.query.filter_by(user_id=current_user.user_id)
        .order_by(YieldPrediction.created_at.desc())
        .limit(8)
        .all()
    )
    return render_template(
        "agriculture/yield_prediction.html",
        metrics=metrics,
        crops_list=crops_list,
        seasons_list=seasons_list,
        states_list=states_list,
        result=result,
        history=history,
    )
