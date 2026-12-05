"""Configuration settings for Problem 1 (Books API & SQLite storage)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

API_BASE_URL = "https://openlibrary.org/search.json"
DEFAULT_SEARCH_QUERY = "python programming"
DEFAULT_BOOK_LIMIT = 10
REQUEST_TIMEOUT_SECONDS = 15

USER_AGENT = "AccuKnox-PythonAssignment/1.0 (https://openlibrary.org)"

DB_PATH = BASE_DIR / "books.db"

MIN_PUBLICATION_YEAR = 1000
