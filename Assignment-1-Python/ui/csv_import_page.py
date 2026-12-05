"""Streamlit page for Module 3: CSV User Import into SQLite."""

import csv
from dataclasses import dataclass
import hashlib
import io
import logging
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Optional

import streamlit as st

from problem3_csv_import import config as csv_config
from problem3_csv_import.database import (
    StoredUser,
    UserDatabaseError,
    close_connection,
    create_table,
    get_all_users,
    initialize_database,
)
from problem3_csv_import.main import (
    CSVImportError,
    ImportSummary,
    _validate_headers,
    import_users_from_csv,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CsvPreviewResult:
    """Result of decoding and checking CSV structure prior to import."""

    is_valid: bool
    headers: List[str]
    preview_rows: List[Dict[str, Any]]
    row_count: int
    error_message: Optional[str] = None


def parse_and_validate_csv_bytes(raw_bytes: bytes) -> CsvPreviewResult:
    """Decode uploaded CSV bytes and validate structure using backend header rules."""
    if not raw_bytes:
        return CsvPreviewResult(
            is_valid=False,
            headers=[],
            preview_rows=[],
            row_count=0,
            error_message="The uploaded CSV file is empty (0 bytes).",
        )

    try:
        decoded_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        return CsvPreviewResult(
            is_valid=False,
            headers=[],
            preview_rows=[],
            row_count=0,
            error_message="Unable to decode file as UTF-8 text. Please upload a valid UTF-8 CSV file.",
        )

    if not decoded_text.strip():
        return CsvPreviewResult(
            is_valid=False,
            headers=[],
            preview_rows=[],
            row_count=0,
            error_message="The uploaded CSV file contains no data.",
        )

    try:
        reader = csv.DictReader(io.StringIO(decoded_text, newline=""))
        _validate_headers(reader.fieldnames)
        headers = [h for h in (reader.fieldnames or []) if h is not None]
        rows: List[Dict[str, Any]] = []
        for idx, row in enumerate(reader, start=2):
            display_row: Dict[str, Any] = {"CSV Row": idx}
            for header in headers:
                display_row[header] = row.get(header, "")
            if None in row and row[None]:
                display_row["Extra Columns"] = ", ".join(str(v) for v in row[None])
            rows.append(display_row)

        return CsvPreviewResult(
            is_valid=True,
            headers=headers,
            preview_rows=rows,
            row_count=len(rows),
        )
    except CSVImportError as exc:
        return CsvPreviewResult(
            is_valid=False,
            headers=[],
            preview_rows=[],
            row_count=0,
            error_message=str(exc),
        )
    except csv.Error as exc:
        return CsvPreviewResult(
            is_valid=False,
            headers=[],
            preview_rows=[],
            row_count=0,
            error_message=f"Malformed CSV syntax: {exc}",
        )


def import_uploaded_csv_bytes(raw_bytes: bytes) -> ImportSummary:
    """Persist uploaded CSV bytes to a temporary file and invoke existing backend import."""
    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".csv",
            delete=False,
        ) as tmp_file:
            tmp_file.write(raw_bytes)
            temp_path = Path(tmp_file.name)

        return import_users_from_csv(csv_path=temp_path, db_path=csv_config.DB_PATH)
    finally:
        if temp_path is not None and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError as exc:
                logger.warning("Failed removing temporary CSV file %s: %s", temp_path, exc)


def load_users_from_db() -> List[StoredUser]:
    """Load all users from the existing SQLite database."""
    conn = None
    try:
        conn = initialize_database(csv_config.DB_PATH)
        create_table(conn)
        return get_all_users(conn)
    finally:
        close_connection(conn)


def users_to_rows(users: List[StoredUser]) -> List[Dict[str, Any]]:
    """Format StoredUser records for display."""
    return [
        {
            "ID": user.id,
            "Name": user.name,
            "Email": user.email,
            "Created At": user.created_at,
        }
        for user in users
    ]


def render_csv_import_page() -> None:
    """Render the CSV User Import Streamlit view."""
    st.subheader("CSV User Import")
    st.caption(
        "Upload a CSV containing `name` and `email` columns, preview and validate structure, "
        "and import unique valid users into SQLite (`users.db`)."
    )

    if "csv_last_summary" not in st.session_state:
        st.session_state["csv_last_summary"] = None
    if "csv_imported_hashes" not in st.session_state:
        st.session_state["csv_imported_hashes"] = set()

    with st.container(border=True):
        uploaded_file = st.file_uploader(
            "Upload CSV File",
            type=["csv"],
            help="Expected columns: name, email",
        )

        sample_bytes: Optional[bytes] = None
        if csv_config.CSV_PATH.exists():
            sample_bytes = csv_config.CSV_PATH.read_bytes()
            st.download_button(
                label="Download Sample CSV Template (users.csv)",
                data=sample_bytes,
                file_name="users.csv",
                mime="text/csv",
            )

    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
        file_hash = hashlib.sha256(raw_bytes).hexdigest()
        preview = parse_and_validate_csv_bytes(raw_bytes)

        st.markdown("#### Uploaded CSV Preview")
        if not preview.is_valid:
            st.error(f"CSV validation failed: {preview.error_message}")
        else:
            st.info(
                f"Structure validated (`{', '.join(preview.headers)}`). "
                f"Detected **{preview.row_count}** data row(s) ready for validation and import."
            )
            if preview.preview_rows:
                st.dataframe(preview.preview_rows, use_container_width=True, hide_index=True)
            else:
                st.warning("The CSV contains valid headers but 0 data rows.")

            already_imported = file_hash in st.session_state["csv_imported_hashes"]
            if already_imported:
                st.info(
                    "This exact CSV file has already been imported during this session. "
                    "Re-importing will safely skip emails already stored in SQLite."
                )

            if st.button("Import Users", type="primary"):
                try:
                    with st.spinner("Validating records and importing users into SQLite..."):
                        summary = import_uploaded_csv_bytes(raw_bytes)
                    st.session_state["csv_last_summary"] = summary
                    st.session_state["csv_imported_hashes"].add(file_hash)

                    if summary.inserted_count > 0:
                        st.success(
                            f"Import complete: {summary.inserted_count} user(s) inserted, "
                            f"{summary.duplicate_skipped_count} duplicate(s) skipped, "
                            f"{summary.invalid_skipped_count} invalid record(s) skipped."
                        )
                    else:
                        st.warning(
                            f"Import finished with 0 new insertions "
                            f"({summary.duplicate_skipped_count} duplicate(s) skipped, "
                            f"{summary.invalid_skipped_count} invalid record(s) skipped)."
                        )
                except (CSVImportError, UserDatabaseError) as exc:
                    logger.error("UI CSV import error: %s", exc)
                    st.error(f"Import failed: {exc}")
                except Exception as exc:
                    logger.exception("Unexpected error in CSV Import UI: %s", exc)
                    st.error("An unexpected error occurred while importing CSV users.")

    summary: Optional[ImportSummary] = st.session_state.get("csv_last_summary")
    if summary is not None:
        st.markdown("#### Last Import Summary")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Processed", summary.total_processed)
        m2.metric("Successfully Inserted", summary.inserted_count)
        m3.metric("Duplicates Skipped", summary.duplicate_skipped_count)
        m4.metric("Invalid Records Skipped", summary.invalid_skipped_count)

        if summary.skipped_records:
            with st.expander(f"Skipped Record Reasons ({len(summary.skipped_records)})", expanded=True):
                skipped_rows = [
                    {
                        "CSV Row": item.row_number,
                        "Category": item.category.upper(),
                        "Reason": item.reason,
                    }
                    for item in summary.skipped_records
                ]
                st.dataframe(skipped_rows, use_container_width=True, hide_index=True)

    st.markdown("#### Current Users Stored in SQLite (`users.db`)")
    if st.button("Refresh Users Table"):
        st.toast("Users table refreshed.")

    try:
        stored_users = load_users_from_db()
    except UserDatabaseError as exc:
        logger.error("Failed loading users from SQLite: %s", exc)
        st.error("Unable to read users from the SQLite database.")
        return
    except Exception as exc:
        logger.exception("Unexpected error loading users table: %s", exc)
        st.error("An unexpected error occurred while loading stored users.")
        return

    if not stored_users:
        st.info("No users are currently stored in `users.db`.")
    else:
        st.caption(f"Total users in database: **{len(stored_users)}**")
        st.dataframe(users_to_rows(stored_users), use_container_width=True, hide_index=True)
