from __future__ import annotations

from datetime import datetime, timedelta, timezone
import secrets
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.extensions import db
from app.models import FarmerProfile, PasswordResetToken, User
from app.services.soil_service import VALID_SOIL_TYPES
from app.utils import create_notification

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        state = request.form.get("state", "").strip()
        district = request.form.get("district", "").strip()
        phone = request.form.get("phone", "").strip()
        soil_type = request.form.get("primary_soil_type", "Loamy").strip()
        lang = "ta" if request.form.get("preferred_language") == "ta" else "en"

        errors = []
        if len(full_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if "@" not in email or "." not in email:
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", soil_types=VALID_SOIL_TYPES)

        user = User(
            full_name=full_name,
            email=email,
            role="farmer",
            preferred_language=lang,
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        profile = FarmerProfile(
            user_id=user.user_id,
            phone=phone,
            state=state or "Tamil Nadu",
            district=district or "",
            primary_soil_type=soil_type,
        )
        db.session.add(profile)
        create_notification(
            user.user_id,
            "Welcome to AgriSmart AI",
            "Your farmer account is active. Complete your profile and run your first soil & crop analysis.",
            category="system",
        )
        db.session.commit()

        flash("Registration successful! Please log in to continue.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", soil_types=VALID_SOIL_TYPES)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard" if current_user.is_admin else "dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

        if not user.is_active:
            flash("Your account has been deactivated by an administrator.", "warning")
            return render_template("auth/login.html")

        login_user(user, remember=remember)
        session["lang"] = user.preferred_language or "en"
        flash(f"Welcome back, {user.full_name}!", "success")

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("admin.dashboard" if user.is_admin else "dashboard.index"))

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("main.home"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    reset_link = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = secrets.token_urlsafe(32)
            expires = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=1)
            db.session.add(PasswordResetToken(user_id=user.user_id, token=token, expires_at=expires))
            db.session.commit()
            reset_link = url_for("auth.reset_password", token=token, _external=True)
        flash(
            "If an account exists for that email, a password reset link has been generated below (local demo mode without SMTP).",
            "info",
        )
    return render_template("auth/forgot_password.html", reset_link=reset_link, mode="request")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    record = PasswordResetToken.query.filter_by(token=token, used=False).first()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if not record or record.expires_at < now:
        flash("Invalid or expired password reset link.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if len(password) < 6 or password != confirm:
            flash("Passwords must match and be at least 6 characters.", "danger")
            return render_template("auth/forgot_password.html", mode="reset", token=token)

        user = db.session.get(User, record.user_id)
        if user:
            user.set_password(password)
        record.used = True
        db.session.commit()
        flash("Password updated successfully. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html", mode="reset", token=token)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    farmer_profile = current_user.profile
    if not farmer_profile:
        farmer_profile = FarmerProfile(user_id=current_user.user_id)
        db.session.add(farmer_profile)
        db.session.commit()

    if request.method == "POST":
        action = request.form.get("action", "update_profile")
        if action == "change_password":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")
            if not current_user.check_password(current_pw):
                flash("Current password is incorrect.", "danger")
            elif len(new_pw) < 6 or new_pw != confirm_pw:
                flash("New passwords must match and be at least 6 characters.", "danger")
            else:
                current_user.set_password(new_pw)
                db.session.commit()
                flash("Password changed successfully.", "success")
            return redirect(url_for("auth.profile"))

        current_user.full_name = request.form.get("full_name", current_user.full_name).strip() or current_user.full_name
        lang = "ta" if request.form.get("preferred_language") == "ta" else "en"
        current_user.preferred_language = lang
        session["lang"] = lang

        farmer_profile.phone = request.form.get("phone", "").strip()
        farmer_profile.state = request.form.get("state", "").strip()
        farmer_profile.district = request.form.get("district", "").strip()
        farmer_profile.village = request.form.get("village", "").strip()
        try:
            farmer_profile.farm_size_hectares = max(0.1, float(request.form.get("farm_size_hectares", 1.0)))
        except ValueError:
            farmer_profile.farm_size_hectares = 1.0
        farmer_profile.primary_soil_type = request.form.get("primary_soil_type", "Loamy").strip()
        farmer_profile.irrigation_source = request.form.get("irrigation_source", "").strip()
        farmer_profile.preferred_crops = request.form.get("preferred_crops", "").strip()

        db.session.commit()
        flash("Farmer profile updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", profile=farmer_profile, soil_types=VALID_SOIL_TYPES)
