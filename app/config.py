import os
from pathlib import Path


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{Path(__file__).resolve().parent.parent / 'instance' / 'mtg_collection.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DELVERLENS_CSV_DIR = Path(os.getenv("DELVERLENS_CSV_DIR", "./delverlens_csv"))
    IMPORTED_SUBDIR = Path(os.getenv("DELVERLENS_IMPORTED_SUBDIR", "imported"))
    SCRYFALL_API_BASE = os.getenv("SCRYFALL_API_BASE", "https://api.scryfall.com")
    SCRYFALL_RATE_LIMIT_DELAY = float(os.getenv("SCRYFALL_RATE_LIMIT_DELAY", "0.12"))
    FILE_WATCH_INTERVAL = float(os.getenv("FILE_WATCH_INTERVAL", "30"))
    MAX_IMPORT_ERRORS = int(os.getenv("MAX_IMPORT_ERRORS", "20"))
    PRICE_HISTORY_THRESHOLD = float(os.getenv("PRICE_HISTORY_THRESHOLD", "0"))
    DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "en")
    HISTORY_QUERY_LIMIT = int(os.getenv("HISTORY_QUERY_LIMIT", "600"))
    HISTORY_TIMELINE_LIMIT = int(os.getenv("HISTORY_TIMELINE_LIMIT", "120"))


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": Config,
}


def get_config(name: str | None = None):
    return config_by_name.get(name or os.getenv("FLASK_ENV", "development"), Config)()
