"""Local Flask mock REST API serving student test scores for Problem 2."""

import logging
from typing import Any, Dict, List

from flask import Flask, jsonify

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)

SAMPLE_STUDENTS: List[Dict[str, Any]] = [
    {"student_id": 101, "student_name": "John", "score": 80},
    {"student_id": 102, "student_name": "David", "score": 90},
    {"student_id": 103, "student_name": "Sarah", "score": 70},
    {"student_id": 104, "student_name": "Alex", "score": 85},
    {"student_id": 105, "student_name": "Mary", "score": 95},
]


def create_app() -> Flask:
    """Create and configure the Flask mock student API application."""
    app = Flask(__name__)

    @app.get("/api/students")
    def get_students():
        return jsonify(SAMPLE_STUDENTS), 200

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    return app


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )
    flask_app = create_app()
    logger.info(
        "Starting mock Student API server at http://%s:%s/api/students",
        config.MOCK_API_HOST,
        config.MOCK_API_PORT,
    )
    flask_app.run(host=config.MOCK_API_HOST, port=config.MOCK_API_PORT, debug=False)
