"""Configuration settings for Problem 3 (CSV User Import)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

CSV_PATH = BASE_DIR / "users.csv"
DB_PATH = BASE_DIR / "users.db"

REQUIRED_HEADERS = ("name", "email")
MAX_EMAIL_LENGTH = 254
