"""Automated tests for Problem 3: CSV validation and SQLite import."""

import pytest

from problem3_csv_import import database, main as csv_main


def test_successful_csv_import(tmp_path):
    csv_file = tmp_path / "users.csv"
    db_file = tmp_path / "users.db"
    csv_file.write_text(
        "name,email\n"
        "  John  , John@Example.com \n"
        "David,david@example.com\n"
        "Sarah,sarah@example.com\n",
        encoding="utf-8",
    )

    summary = csv_main.import_users_from_csv(csv_path=csv_file, db_path=db_file)

    assert summary.total_processed == 3
    assert summary.inserted_count == 3
    assert summary.duplicate_skipped_count == 0
    assert summary.invalid_skipped_count == 0

    conn = database.initialize_database(db_file)
    try:
        users = database.get_all_users(conn)
        assert len(users) == 3
        assert users[0].name == "John"
        assert users[0].email == "john@example.com"
    finally:
        database.close_connection(conn)


def test_missing_csv_file(tmp_path):
    missing_csv = tmp_path / "does_not_exist.csv"
    db_file = tmp_path / "users.db"

    with pytest.raises(csv_main.CSVImportError, match="not found"):
        csv_main.import_users_from_csv(csv_path=missing_csv, db_path=db_file)


def test_empty_csv_file(tmp_path):
    empty_csv = tmp_path / "empty.csv"
    db_file = tmp_path / "users.db"
    empty_csv.write_text("", encoding="utf-8")

    with pytest.raises(csv_main.CSVImportError, match="empty"):
        csv_main.import_users_from_csv(csv_path=empty_csv, db_path=db_file)


def test_missing_csv_headers(tmp_path):
    bad_csv = tmp_path / "bad_headers.csv"
    db_file = tmp_path / "users.db"
    bad_csv.write_text("username,phone\nJohn,12345\n", encoding="utf-8")

    with pytest.raises(csv_main.CSVImportError, match="Missing required CSV column"):
        csv_main.import_users_from_csv(csv_path=bad_csv, db_path=db_file)


def test_invalid_email_and_empty_name(tmp_path):
    csv_file = tmp_path / "invalid_rows.csv"
    db_file = tmp_path / "users.db"
    csv_file.write_text(
        "name,email\n"
        "Valid User,valid@example.com\n"
        "Bad Email,not-an-email\n"
        "Bad Dots,user..name@example.com\n"
        "   ,emptyname@example.com\n"
        "No Email,\n"
        "Extra Col,extra@example.com,unexpected\n",
        encoding="utf-8",
    )

    summary = csv_main.import_users_from_csv(csv_path=csv_file, db_path=db_file)

    assert summary.total_processed == 6
    assert summary.inserted_count == 1
    assert summary.duplicate_skipped_count == 0
    assert summary.invalid_skipped_count == 5
    assert len(summary.skipped_records) == 5


def test_duplicate_email_in_csv(tmp_path):
    csv_file = tmp_path / "dup_in_csv.csv"
    db_file = tmp_path / "users.db"
    csv_file.write_text(
        "name,email\n"
        "John,john@example.com\n"
        "John Copy,  JOHN@example.com \n"
        "Mary,mary@example.com\n",
        encoding="utf-8",
    )

    summary = csv_main.import_users_from_csv(csv_path=csv_file, db_path=db_file)

    assert summary.total_processed == 3
    assert summary.inserted_count == 2
    assert summary.duplicate_skipped_count == 1
    assert summary.invalid_skipped_count == 0
    assert "Duplicate email within CSV" in summary.skipped_records[0].reason


def test_duplicate_email_already_in_database_and_repeated_import(tmp_path):
    csv_file = tmp_path / "users.csv"
    db_file = tmp_path / "users.db"
    csv_file.write_text(
        "name,email\n"
        "John,john@example.com\n"
        "David,david@example.com\n",
        encoding="utf-8",
    )

    first = csv_main.import_users_from_csv(csv_path=csv_file, db_path=db_file)
    assert (first.inserted_count, first.duplicate_skipped_count) == (2, 0)

    # Repeated import with the exact same CSV should insert 0 and skip 2
    second = csv_main.import_users_from_csv(csv_path=csv_file, db_path=db_file)
    assert (second.inserted_count, second.duplicate_skipped_count) == (0, 2)
    assert "already exists in database" in second.skipped_records[0].reason

    # Subsequent CSV containing one existing email and one new email
    csv_file_2 = tmp_path / "users_more.csv"
    csv_file_2.write_text(
        "name,email\n"
        "John Again,JOHN@example.com\n"
        "Alex,alex@example.com\n",
        encoding="utf-8",
    )
    third = csv_main.import_users_from_csv(csv_path=csv_file_2, db_path=db_file)
    assert (third.inserted_count, third.duplicate_skipped_count) == (1, 1)

    conn = database.initialize_database(db_file)
    try:
        users = database.get_all_users(conn)
        assert [u.email for u in users] == [
            "john@example.com",
            "david@example.com",
            "alex@example.com",
        ]
    finally:
        database.close_connection(conn)
