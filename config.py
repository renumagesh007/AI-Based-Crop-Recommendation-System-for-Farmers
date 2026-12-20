import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application configuration loaded from environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-smart-agri-change-in-production")

    # Prefer configured DATABASE_URL (e.g., mysql+pymysql://...), otherwise local SQLite
    _default_sqlite = f"sqlite:///{(BASE_DIR / 'smart_agriculture.db').as_posix()}"
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _default_sqlite
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    UPLOAD_FOLDER = str(BASE_DIR / "app" / "static" / "uploads")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "8")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "").strip()
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()

    DATASETS_DIR = str(BASE_DIR / "datasets")
    ML_MODELS_DIR = str(BASE_DIR / "ml" / "models")
    DISEASE_MODEL_PATH = str(BASE_DIR / "ml" / "models" / "plant_disease_model.keras")
    DISEASE_LABELS_PATH = str(BASE_DIR / "ml" / "models" / "disease_labels.json")


class TestConfig(Config):
    """Testing configuration using an isolated in-memory or temporary SQLite database."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
