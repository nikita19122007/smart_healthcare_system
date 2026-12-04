"""Application configuration for Smart Healthcare – Hospital & Doctor Discovery Portal."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration supporting MySQL Community Edition and local SQLite fallback."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-smart-healthcare-tn-secret-key-change-me")

    # Database backend: 'auto', 'mysql', or 'sqlite'
    DB_BACKEND = os.getenv("DB_BACKEND", "auto").strip().lower()

    # MySQL Community Edition settings
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "smart_healthcare_tn")

    # Local SQLite path (for environments where MySQL server is not yet installed)
    SQLITE_DB_PATH = str(BASE_DIR / os.getenv("SQLITE_DB_PATH", "instance/smart_healthcare_local.db"))

    # File upload security settings
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB limit per request
    ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

    # Secure session cookie defaults
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # Demo data seeding toggle
    SEED_DEMO_DATA = os.getenv("SEED_DEMO_DATA", "true").lower() == "true"
