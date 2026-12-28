import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    BASE_DIR = BASE_DIR
    SECRET_KEY = os.environ.get("ANNA_SECRET_KEY") or secrets.token_hex(32)
    DATABASE_PATH = Path(os.environ.get("ANNA_DB_PATH", BASE_DIR / "database" / "anna.db"))

    # Uploads
    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
    SCAN_UPLOAD_FOLDER = UPLOAD_FOLDER / "scans"
    DIARY_UPLOAD_FOLDER = UPLOAD_FOLDER / "diary"
    COMMUNITY_UPLOAD_FOLDER = UPLOAD_FOLDER / "community"
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/webp"}
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB

    # ML Model configuration (supports TensorFlow/Keras .keras/.h5 AND ONNX .onnx)
    ML_MODEL_DIR = BASE_DIR / "ml" / "model"
    ML_MODEL_PATHS = [
        ML_MODEL_DIR / "anna_model.keras",
        ML_MODEL_DIR / "anna_model.h5",
        ML_MODEL_DIR / "model.keras",
        ML_MODEL_DIR / "model.h5",
    ]
    ML_ONNX_PATHS = [
        ML_MODEL_DIR / "anna_model.onnx",
        ML_MODEL_DIR / "model.onnx",
    ]
    ML_MODEL_CONFIG_PATH = BASE_DIR / "ml" / "model_config.json"
    ML_PREPROCESSOR_PATH = BASE_DIR / "ml" / "preprocessor_config.json"
    ML_LABELS_PATH = BASE_DIR / "ml" / "class_labels.json"
    ML_INPUT_SIZE = (224, 224)
    LOW_CONFIDENCE_THRESHOLD = 0.65

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days

    # External Weather API (Open-Meteo requires no API key)
    OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
    OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
    DEFAULT_CITY = "Bengaluru"
    DEFAULT_LAT = 12.9716
    DEFAULT_LON = 77.5946

    # Demo mode notice
    APP_NAME = "ANNA"
    APP_FULL_NAME = "ANNA – AI Powered Crop Disease Identification Application"
    APP_TAGLINE = "Every Leaf Has a Story. ANNA Helps You Understand It."

    @classmethod
    def ensure_directories(cls):
        for folder in (
            cls.DATABASE_PATH.parent,
            cls.SCAN_UPLOAD_FOLDER,
            cls.DIARY_UPLOAD_FOLDER,
            cls.COMMUNITY_UPLOAD_FOLDER,
            cls.ML_MODEL_DIR,
        ):
            folder.mkdir(parents=True, exist_ok=True)
