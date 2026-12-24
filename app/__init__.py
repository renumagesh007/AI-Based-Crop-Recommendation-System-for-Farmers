from __future__ import annotations

from pathlib import Path
from flask import Flask, render_template, session
from flask_login import current_user

from config import Config
from app.extensions import csrf, db, login_manager
from app.i18n.translations import get_translation
from app.models import Notification, SystemModule, User


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_class)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.agriculture import agriculture_bp
    from app.blueprints.market_calendar import market_bp
    from app.blueprints.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(agriculture_bp)
    app.register_blueprint(market_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        lang = session.get("lang")
        if not lang and current_user.is_authenticated:
            lang = current_user.preferred_language or "en"
        lang = "ta" if lang == "ta" else "en"

        unread_count = 0
        if current_user.is_authenticated:
            unread_count = Notification.query.filter_by(
                user_id=current_user.user_id, is_read=False
            ).count()

        enabled_modules = {}
        try:
            for mod in SystemModule.query.all():
                enabled_modules[mod.module_key] = bool(mod.is_enabled)
        except Exception:
            pass

        return {
            "current_lang": lang,
            "t": lambda key: get_translation(key, lang),
            "unread_notifications_count": unread_count,
            "enabled_modules": enabled_modules,
        }

    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/error.html", code=403, message="Administrator access required."), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/error.html", code=404, message="The requested page could not be found."), 404

    with app.app_context():
        db.create_all()
        from database.seed_data import seed_database
        seed_database()

    return app
