"""REST API client for fetching and normalizing book data from Open Library."""

import logging
from typing import Any, List, Optional

import requests

try:
    from . import config
    from .models import Book, normalize_authors, validate_publication_year
except ImportError:
    import config
    from models import Book, normalize_authors, validate_publication_year

logger = logging.getLogger(__name__)


class BookAPIError(Exception):
    """Raised when fetching or parsing the books API response fails."""


def parse_book_record(raw_doc: Any, index: int) -> Optional[Book]:
    """Parse and validate a single raw book record from the API response.

    Returns a Book instance or None if the record is malformed.
    """
    if not isinstance(raw_doc, dict):
        logger.warning("Skipping record %d: expected dict, got %s", index, type(raw_doc).__name__)
        return None

    raw_title = raw_doc.get("title")
    if not isinstance(raw_title, str) or not raw_title.strip():
        logger.warning("Skipping record %d: missing or empty 'title'", index)
        return None
    title = raw_title.strip()

    try:
        author = normalize_authors(raw_doc.get("author_name"))
    except ValueError as exc:
        logger.warning("Skipping record %d (%r): %s", index, title, exc)
        return None

    try:
        publication_year = validate_publication_year(raw_doc.get("first_publish_year"))
    except ValueError as exc:
        logger.warning("Skipping record %d (%r): %s", index, title, exc)
        return None

    raw_key = raw_doc.get("key")
    external_id: Optional[str] = None
    if isinstance(raw_key, str) and raw_key.strip():
        external_id = raw_key.strip()
    elif raw_key is not None:
        logger.warning("Skipping record %d (%r): invalid 'key' type", index, title)
        return None

    return Book(
        title=title,
        author=author,
        publication_year=publication_year,
        external_id=external_id,
    )


def fetch_books(
    query: str = config.DEFAULT_SEARCH_QUERY,
    limit: int = config.DEFAULT_BOOK_LIMIT,
    api_url: str = config.API_BASE_URL,
    timeout: int = config.REQUEST_TIMEOUT_SECONDS,
) -> List[Book]:
    """Fetch book records from the Open Library Search API.

    Args:
        query: Search query string.
        limit: Maximum number of records to request.
        api_url: API endpoint URL.
        timeout: HTTP request timeout in seconds.

    Returns:
        A list of validated Book instances.

    Raises:
        BookAPIError: On network, timeout, HTTP, or JSON structure errors.
    """
    if limit <= 0:
        raise ValueError("limit must be a positive integer")

    params = {
        "q": query,
        "limit": limit,
        "fields": "key,title,author_name,first_publish_year",
    }
    headers = {"User-Agent": config.USER_AGENT}

    logger.info("Fetching up to %d books from API (query=%r)", limit, query)

    try:
        response = requests.get(api_url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
    except requests.exceptions.Timeout as exc:
        logger.error("API request timed out after %s seconds: %s", timeout, exc)
        raise BookAPIError(f"Request timed out after {timeout} seconds.") from exc
    except requests.exceptions.ConnectionError as exc:
        logger.error("Connection error while contacting books API: %s", exc)
        raise BookAPIError("Unable to connect to the books API. Check your network connection.") from exc
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        logger.error("HTTP error %s from books API: %s", status, exc)
        raise BookAPIError(f"Books API returned HTTP status {status}.") from exc
    except requests.exceptions.RequestException as exc:
        logger.error("Unexpected request error while contacting books API: %s", exc)
        raise BookAPIError(f"Failed to query books API: {exc}") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        logger.error("Invalid JSON received from books API: %s", exc)
        raise BookAPIError("Books API returned invalid JSON.") from exc

    if not isinstance(payload, dict):
        logger.error("Unexpected JSON root type: expected dict, got %s", type(payload).__name__)
        raise BookAPIError("Unexpected API response structure: JSON root is not an object.")

    docs = payload.get("docs")
    if not isinstance(docs, list):
        logger.error("Unexpected API response structure: 'docs' field missing or not a list")
        raise BookAPIError("Unexpected API response structure: 'docs' list not found.")

    books: List[Book] = []
    for index, raw_doc in enumerate(docs):
        book = parse_book_record(raw_doc, index)
        if book is not None:
            books.append(book)

    logger.info("Parsed %d valid books out of %d records returned by API", len(books), len(docs))
    return books
