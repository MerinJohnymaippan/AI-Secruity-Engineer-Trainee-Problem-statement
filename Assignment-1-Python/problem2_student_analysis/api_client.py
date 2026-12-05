"""REST API client for retrieving student score records."""

import logging
from typing import Any, List

import requests

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


class StudentAPIError(Exception):
    """Raised when retrieving or decoding student data from the REST API fails."""


def fetch_student_records(
    api_url: str = config.API_URL,
    timeout: int = config.REQUEST_TIMEOUT_SECONDS,
) -> List[Any]:
    """Fetch raw student records via HTTP GET from the configured REST endpoint.

    This module is intentionally decoupled from validation and statistics logic.
    Raises StudentAPIError on any network, HTTP, timeout, or JSON error.
    """
    logger.info("Requesting student scores from %s", api_url)
    try:
        response = requests.get(api_url, timeout=timeout)
        response.raise_for_status()
    except requests.exceptions.Timeout as exc:
        logger.error("Student API request timed out after %s seconds: %s", timeout, exc)
        raise StudentAPIError(f"Request timed out after {timeout} seconds.") from exc
    except requests.exceptions.ConnectionError as exc:
        logger.error("Connection failed for student API %s: %s", api_url, exc)
        raise StudentAPIError(
            f"Unable to connect to student API at {api_url}. "
            "Start the mock Flask server (python problem2_student_analysis/mock_api.py) "
            "or run main.py with --with-mock-server."
        ) from exc
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        logger.error("HTTP error %s from student API: %s", status, exc)
        raise StudentAPIError(f"Student API returned HTTP status {status}.") from exc
    except requests.exceptions.RequestException as exc:
        logger.error("Unexpected request error from student API: %s", exc)
        raise StudentAPIError(f"Failed to contact student API: {exc}") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        logger.error("Invalid JSON received from student API: %s", exc)
        raise StudentAPIError("Student API returned invalid JSON.") from exc

    if not isinstance(payload, list):
        logger.error(
            "Unexpected student API response type: expected list, got %s",
            type(payload).__name__,
        )
        raise StudentAPIError("Unexpected API response structure: expected a JSON array.")

    logger.info("Retrieved %d raw student records from API", len(payload))
    return payload
