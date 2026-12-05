"""Data models and validation helpers for Problem 1."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

try:
    from . import config
except ImportError:
    import config


@dataclass(frozen=True)
class Book:
    """Represents a normalized book record."""

    title: str
    author: Optional[str]
    publication_year: Optional[int]
    external_id: Optional[str]
    id: Optional[int] = None
    created_at: Optional[str] = None


def normalize_authors(raw_authors: Any) -> Optional[str]:
    """Normalize author information from string or list into a clean string.

    Returns None when no valid author name is provided.
    """
    if raw_authors is None:
        return None

    if isinstance(raw_authors, str):
        cleaned = raw_authors.strip()
        return cleaned if cleaned else None

    if isinstance(raw_authors, list):
        cleaned_names = []
        seen = set()
        for item in raw_authors:
            if isinstance(item, str):
                name = item.strip()
                if name and name.lower() not in seen:
                    seen.add(name.lower())
                    cleaned_names.append(name)
        return ", ".join(cleaned_names) if cleaned_names else None

    raise ValueError(f"Unsupported author format: {type(raw_authors).__name__}")


def validate_publication_year(raw_year: Any) -> Optional[int]:
    """Validate and convert publication year to an integer within valid bounds.

    Returns None if raw_year is None or empty string.
    Raises ValueError if raw_year is non-numeric or outside expected year bounds.
    """
    if raw_year is None:
        return None

    if isinstance(raw_year, bool):
        raise ValueError("Publication year cannot be a boolean")

    if isinstance(raw_year, str):
        stripped = raw_year.strip()
        if not stripped:
            return None
        try:
            year = int(stripped)
        except ValueError as exc:
            raise ValueError(f"Invalid publication year string: {raw_year!r}") from exc
    elif isinstance(raw_year, int):
        year = raw_year
    else:
        raise ValueError(f"Invalid publication year type: {type(raw_year).__name__}")

    max_year = datetime.now(timezone.utc).year + 1
    if year < config.MIN_PUBLICATION_YEAR or year > max_year:
        raise ValueError(
            f"Publication year {year} out of valid range "
            f"[{config.MIN_PUBLICATION_YEAR}, {max_year}]"
        )

    return year
