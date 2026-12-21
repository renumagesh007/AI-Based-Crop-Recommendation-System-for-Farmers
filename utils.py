from __future__ import annotations

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user

from app.extensions import db
from app.models import Notification, RecommendationHistory, SystemModule


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_admin:
            abort(403)
        return view_func(*args, **kwargs)
    return wrapped


def is_module_enabled(module_key: str) -> bool:
    mod = SystemModule.query.filter_by(module_key=module_key).first()
    return True if mod is None else bool(mod.is_enabled)


def require_module(module_key: str):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not is_module_enabled(module_key):
                flash(
                    "This module is currently disabled by the system administrator.",
                    "warning",
                )
                return redirect(url_for("dashboard.index"))
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


def log_history(
    user_id: int,
    module_name: str,
    summary_title: str,
    input_summary: str,
    output_summary: str,
    reference_id: int | None = None,
) -> None:
    db.session.add(
        RecommendationHistory(
            user_id=user_id,
            module_name=module_name,
            summary_title=summary_title,
            input_summary=input_summary,
            output_summary=output_summary,
            reference_id=reference_id,
        )
    )


def create_notification(user_id: int, title: str, message: str, category: str = "system") -> None:
    db.session.add(
        Notification(
            user_id=user_id,
            title=title,
            message=message,
            category=category,
        )
    )


def safe_float(value, field_name: str = "value") -> tuple[float | None, str | None]:
    try:
        num = float(value)
        if num != num:  # NaN check
            return None, f"{field_name} must be a valid number."
        return num, None
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number."
