"""Configuration settings for Problem 2 (Student Performance Analysis)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

MOCK_API_HOST = "127.0.0.1"
MOCK_API_PORT = 5000
API_URL = f"http://{MOCK_API_HOST}:{MOCK_API_PORT}/api/students"
REQUEST_TIMEOUT_SECONDS = 10

PASSING_SCORE = 40.0
MIN_SCORE = 0.0
MAX_SCORE = 100.0

OUTPUT_DIR = BASE_DIR / "output"
CHART_PATH = OUTPUT_DIR / "student_scores.png"
