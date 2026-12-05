"""Automated tests for the Streamlit dashboard and UI integration modules."""

from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from problem1_books.api_client import BookAPIError
from problem1_books.models import Book
from problem2_student_analysis.api_client import StudentAPIError
from problem2_student_analysis.data_processor import validate_and_process_records
from ui import books_page, csv_import_page, students_page

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_app_renders_books_page_and_fetches_books(tmp_path, monkeypatch):
    temp_db = tmp_path / "ui_books.db"
    monkeypatch.setattr(books_page.books_config, "DB_PATH", temp_db)

    sample_books = [
        Book(
            title="Fluent Python",
            author="Luciano Ramalho",
            publication_year=2015,
            external_id="/works/OL100W",
        ),
        Book(
            title="Clean Architecture",
            author="Robert C. Martin",
            publication_year=2017,
            external_id="/works/OL101W",
        ),
    ]

    with patch("ui.books_page.fetch_books", return_value=sample_books):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        assert not at.exception

        fetch_btn = next(b for b in at.button if b.label == "Fetch Books")
        fetch_btn.click().run()

        assert not at.exception
        assert any("2 newly inserted, 0 duplicates skipped" in s.value for s in at.success)
        assert any(m.label == "Total Stored Books" and m.value == "2" for m in at.metric)

        # Clicking Fetch Books again skips duplicates via existing backend DB logic
        fetch_btn = next(b for b in at.button if b.label == "Fetch Books")
        fetch_btn.click().run()
        assert any("0 newly inserted, 2 duplicates skipped" in s.value for s in at.success)


def test_books_page_handles_api_failure(tmp_path, monkeypatch):
    temp_db = tmp_path / "ui_books_err.db"
    monkeypatch.setattr(books_page.books_config, "DB_PATH", temp_db)

    with patch("ui.books_page.fetch_books", side_effect=BookAPIError("Unable to connect to books API")):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        fetch_btn = next(b for b in at.button if b.label == "Fetch Books")
        fetch_btn.click().run()

        assert not at.exception
        assert any("API error: Unable to connect to books API" in e.value for e in at.error)


def test_students_page_fetch_metrics_chart_and_api_failure(tmp_path, monkeypatch):
    temp_chart = tmp_path / "output" / "student_scores.png"
    monkeypatch.setattr(students_page.students_config, "CHART_PATH", temp_chart)

    raw_students = [
        {"student_id": 101, "student_name": "John", "score": 80},
        {"student_id": 102, "student_name": "David", "score": 90},
        {"student_id": 103, "student_name": "Sarah", "score": 35},
        {"student_id": 104, "student_name": "Bad", "score": 150},
    ]

    with patch("ui.students_page.fetch_student_records", return_value=raw_students):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        nav_radio = at.sidebar.radio[0]
        nav_radio.set_value("Student Performance").run()
        assert not at.exception

        # Switch to custom URL mode so running_mock_server isn't spawned during mocked unit test
        mode_radio = next(r for r in at.radio if r.label == "API Source Mode")
        mode_radio.set_value("Running / Custom REST API URL").run()

        fetch_btn = next(b for b in at.button if b.label == "Fetch Student Data")
        fetch_btn.click().run()

        assert not at.exception
        assert temp_chart.exists()
        assert any(m.label == "Total Students" and m.value == "3" for m in at.metric)
        assert any(m.label == "Average Score" and m.value == "68.33" for m in at.metric)
        assert any(m.label == "Passed (>= 40)" and m.value == "2" for m in at.metric)
        assert any(m.label == "Failed (< 40)" and m.value == "1" for m in at.metric)

    # Verify API failure notification without exposing tracebacks
    with patch(
        "ui.students_page.fetch_student_records",
        side_effect=StudentAPIError("Connection refused"),
    ):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        at.sidebar.radio[0].set_value("Student Performance").run()
        mode_radio = next(r for r in at.radio if r.label == "API Source Mode")
        mode_radio.set_value("Running / Custom REST API URL").run()
        fetch_btn = next(b for b in at.button if b.label == "Fetch Student Data")
        fetch_btn.click().run()

        assert not at.exception
        assert any("API error: Connection refused" in e.value for e in at.error)


def test_build_interactive_score_chart():
    analysis = validate_and_process_records(
        [
            {"student_id": 101, "student_name": "John", "score": 80},
            {"student_id": 102, "student_name": "Mary", "score": 95},
        ]
    )
    chart = students_page.build_interactive_score_chart(analysis)
    spec = chart.to_dict()
    assert spec["title"] == "Student Test Score Analysis"
    assert len(spec["layer"]) == 4


def test_csv_preview_validation_and_import_helpers(tmp_path, monkeypatch):
    temp_db = tmp_path / "ui_users.db"
    monkeypatch.setattr(csv_import_page.csv_config, "DB_PATH", temp_db)

    # Empty CSV
    empty_res = csv_import_page.parse_and_validate_csv_bytes(b"")
    assert not empty_res.is_valid
    assert "empty" in empty_res.error_message.lower()

    # Invalid UTF-8
    bad_utf8 = csv_import_page.parse_and_validate_csv_bytes(b"\xff\xfe\x00")
    assert not bad_utf8.is_valid
    assert "UTF-8" in bad_utf8.error_message

    # Missing required headers
    missing_hdr = csv_import_page.parse_and_validate_csv_bytes(b"username,phone\nAlice,123\n")
    assert not missing_hdr.is_valid
    assert "Missing required CSV column" in missing_hdr.error_message

    # Valid CSV with duplicates and invalid email
    valid_bytes = (
        b"name,email\n"
        b"Alice,alice@example.com\n"
        b"Alice Dup,ALICE@example.com\n"
        b"Bad User,invalid-email\n"
    )
    preview = csv_import_page.parse_and_validate_csv_bytes(valid_bytes)
    assert preview.is_valid
    assert preview.row_count == 3

    summary = csv_import_page.import_uploaded_csv_bytes(valid_bytes)
    assert summary.total_processed == 3
    assert summary.inserted_count == 1
    assert summary.duplicate_skipped_count == 1
    assert summary.invalid_skipped_count == 1

    # Repeated import skips already-stored email
    summary_repeat = csv_import_page.import_uploaded_csv_bytes(valid_bytes)
    assert summary_repeat.inserted_count == 0
    assert summary_repeat.duplicate_skipped_count == 2
    assert summary_repeat.invalid_skipped_count == 1

    stored_users = csv_import_page.load_users_from_db()
    assert len(stored_users) == 1
    assert stored_users[0].email == "alice@example.com"


def test_csv_import_page_renders_cleanly(tmp_path, monkeypatch):
    temp_db = tmp_path / "ui_csv_render.db"
    monkeypatch.setattr(csv_import_page.csv_config, "DB_PATH", temp_db)

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    at.sidebar.radio[0].set_value("CSV User Import").run()

    assert not at.exception
    assert any("CSV User Import" in sub.value for sub in at.subheader)
