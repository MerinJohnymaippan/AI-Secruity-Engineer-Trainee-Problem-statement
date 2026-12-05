"""Entry point for Problem 3: Validate CSV user records and import into SQLite."""

import argparse
import csv
from dataclasses import dataclass
import logging
from pathlib import Path
import sys
from typing import List, Optional, Sequence, Set, Tuple, Union

try:
    from . import config
    from .database import (
        UserDatabaseError,
        close_connection,
        create_table,
        email_exists,
        get_all_users,
        initialize_database,
        insert_user,
    )
    from .validator import validate_user_record
except ImportError:
    import config
    from database import (
        UserDatabaseError,
        close_connection,
        create_table,
        email_exists,
        get_all_users,
        initialize_database,
        insert_user,
    )
    from validator import validate_user_record

logger = logging.getLogger(__name__)


class CSVImportError(Exception):
    """Raised when the CSV input file cannot be read or has invalid structure."""


@dataclass(frozen=True)
class SkippedRecord:
    """Tracks a CSV row that was skipped during import."""

    row_number: int
    category: str  # "duplicate" or "invalid"
    reason: str


@dataclass(frozen=True)
class ImportSummary:
    """Summary counts and details for a CSV import execution."""

    total_processed: int
    inserted_count: int
    duplicate_skipped_count: int
    invalid_skipped_count: int
    skipped_records: List[SkippedRecord]


def _validate_csv_file(csv_path: Path) -> None:
    """Ensure the CSV file exists, is a regular file, and is non-empty."""
    if not csv_path.exists():
        raise CSVImportError(f"CSV file not found: {csv_path}")
    if not csv_path.is_file():
        raise CSVImportError(f"CSV path is not a file: {csv_path}")
    if csv_path.stat().st_size == 0:
        raise CSVImportError(f"CSV file is empty: {csv_path}")


def _validate_headers(fieldnames: Optional[Sequence[str]]) -> Tuple[str, str]:
    """Validate required CSV headers and map normalized header names to raw keys."""
    if not fieldnames:
        raise CSVImportError("CSV file is empty or missing a header row.")

    normalized_map = {}
    for raw_header in fieldnames:
        if raw_header is None:
            continue
        cleaned = raw_header.strip().lower()
        if cleaned and cleaned not in normalized_map:
            normalized_map[cleaned] = raw_header

    missing = [h for h in config.REQUIRED_HEADERS if h not in normalized_map]
    if missing:
        raise CSVImportError(
            f"Missing required CSV column(s): {', '.join(missing)}. "
            f"Expected headers: {', '.join(config.REQUIRED_HEADERS)}."
        )

    return normalized_map["name"], normalized_map["email"]


def import_users_from_csv(
    csv_path: Union[str, Path] = config.CSV_PATH,
    db_path: Union[str, Path] = config.DB_PATH,
) -> ImportSummary:
    """Read, validate, and import users from a CSV file into SQLite."""
    source = Path(csv_path)
    _validate_csv_file(source)

    total_processed = 0
    inserted_count = 0
    duplicate_skipped_count = 0
    invalid_skipped_count = 0
    skipped_records: List[SkippedRecord] = []
    seen_emails_in_csv: Set[str] = set()

    conn = None
    try:
        conn = initialize_database(db_path)
        create_table(conn)

        with source.open(mode="r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            name_key, email_key = _validate_headers(reader.fieldnames)

            for row_number, row in enumerate(reader, start=2):
                total_processed += 1

                # Detect malformed rows with extra columns or missing columns.
                if None in row:
                    reason = "Malformed row: unexpected extra columns."
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    invalid_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="invalid", reason=reason)
                    )
                    continue

                raw_name = row.get(name_key)
                raw_email = row.get(email_key)
                if raw_name is None or raw_email is None:
                    reason = "Malformed row: missing expected column value."
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    invalid_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="invalid", reason=reason)
                    )
                    continue

                validation = validate_user_record(raw_name, raw_email)
                if not validation.is_valid or validation.user is None:
                    reason = validation.reason or "Validation failed."
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    invalid_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="invalid", reason=reason)
                    )
                    continue

                user = validation.user

                if user.email in seen_emails_in_csv:
                    reason = f"Duplicate email within CSV: {user.email}"
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    duplicate_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="duplicate", reason=reason)
                    )
                    continue

                seen_emails_in_csv.add(user.email)

                if email_exists(conn, user.email):
                    reason = f"Email already exists in database: {user.email}"
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    duplicate_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="duplicate", reason=reason)
                    )
                    continue

                if insert_user(conn, user.name, user.email):
                    inserted_count += 1
                    logger.info("Row %d imported successfully", row_number)
                else:
                    reason = f"Email already exists in database: {user.email}"
                    logger.warning("Row %d skipped (%s)", row_number, reason)
                    duplicate_skipped_count += 1
                    skipped_records.append(
                        SkippedRecord(row_number=row_number, category="duplicate", reason=reason)
                    )

        total_in_db = len(get_all_users(conn))
        logger.info(
            "CSV import completed: processed=%d, inserted=%d, duplicates=%d, invalid=%d, total_in_db=%d",
            total_processed,
            inserted_count,
            duplicate_skipped_count,
            invalid_skipped_count,
            total_in_db,
        )
    except OSError as exc:
        logger.error("Failed reading CSV file %s: %s", source, exc)
        raise CSVImportError(f"Unable to read CSV file: {exc}") from exc
    except csv.Error as exc:
        logger.error("CSV parsing error in %s: %s", source, exc)
        raise CSVImportError(f"Malformed CSV syntax: {exc}") from exc
    finally:
        close_connection(conn)

    return ImportSummary(
        total_processed=total_processed,
        inserted_count=inserted_count,
        duplicate_skipped_count=duplicate_skipped_count,
        invalid_skipped_count=invalid_skipped_count,
        skipped_records=skipped_records,
    )


def format_import_summary(summary: ImportSummary) -> str:
    """Format the CSV import summary and skipped record details."""
    lines = [
        "CSV IMPORT SUMMARY",
        f"Total records processed: {summary.total_processed}",
        f"Successfully inserted: {summary.inserted_count}",
        f"Duplicate records skipped: {summary.duplicate_skipped_count}",
        f"Invalid records skipped: {summary.invalid_skipped_count}",
    ]

    if summary.skipped_records:
        lines.append("")
        lines.append("Skipped record details:")
        for skipped in summary.skipped_records:
            lines.append(
                f"  - Row {skipped.row_number} [{skipped.category.upper()}]: {skipped.reason}"
            )

    return "\n".join(lines)


def configure_logging() -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Validate user records from CSV and import them into SQLite."
    )
    parser.add_argument(
        "--csv-path",
        type=Path,
        default=config.CSV_PATH,
        help=f"Path to input CSV file (default: {config.CSV_PATH})",
    )
    parser.add_argument(
        "--db-path",
        type=Path,
        default=config.DB_PATH,
        help=f"Path to SQLite database file (default: {config.DB_PATH})",
    )
    return parser.parse_args(argv)


def main() -> int:
    """Application main entry point."""
    configure_logging()
    args = parse_args()
    try:
        summary = import_users_from_csv(csv_path=args.csv_path, db_path=args.db_path)
    except (CSVImportError, UserDatabaseError) as exc:
        print(f"CSV import failed: {exc}", file=sys.stderr)
        return 1

    print()
    print(format_import_summary(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
