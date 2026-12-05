"""Input validation and normalization for CSV user records."""

from dataclasses import dataclass
import re
from typing import Optional

try:
    from . import config
except ImportError:
    import config

# Syntax-only email format check; does NOT verify mailbox existence or deliverability.
EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$"
)


@dataclass(frozen=True)
class ValidatedUser:
    """Represents a cleaned and validated user record ready for persistence."""

    name: str
    email: str


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating a raw CSV user record."""

    is_valid: bool
    user: Optional[ValidatedUser] = None
    reason: Optional[str] = None


def normalize_email(raw_email: str) -> str:
    """Trim surrounding whitespace and lowercase an email address for consistency."""
    return raw_email.strip().lower()


def is_valid_email_format(email: str) -> bool:
    """Validate email syntax using structural and regex checks.

    Note: Syntactic validation does not verify that the domain or mailbox exists.
    """
    if not email or len(email) > config.MAX_EMAIL_LENGTH:
        return False
    if not EMAIL_REGEX.match(email):
        return False

    local_part, _, domain_part = email.partition("@")
    if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
        return False
    if ".." in domain_part:
        return False
    return True


def validate_user_record(raw_name: Optional[str], raw_email: Optional[str]) -> ValidationResult:
    """Trim and validate a user's name and email address."""
    if raw_name is None or not isinstance(raw_name, str):
        return ValidationResult(is_valid=False, reason="Missing name column or value.")

    if raw_email is None or not isinstance(raw_email, str):
        return ValidationResult(is_valid=False, reason="Missing email column or value.")

    name = raw_name.strip()
    if not name:
        return ValidationResult(is_valid=False, reason="Name is empty.")

    email = normalize_email(raw_email)
    if not email:
        return ValidationResult(is_valid=False, reason="Email is empty.")

    if not is_valid_email_format(email):
        return ValidationResult(
            is_valid=False,
            reason=f"Invalid email format: {raw_email.strip()!r}",
        )

    return ValidationResult(
        is_valid=True,
        user=ValidatedUser(name=name, email=email),
    )
