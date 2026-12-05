"""Automated tests for Problem 1: Books API retrieval and SQLite storage."""

import sqlite3
from unittest.mock import Mock, patch

import pytest
import requests

from problem1_books import api_client, database
from problem1_books.models import Book


def _mock_response(json_data=None, status_code=200, json_error=None):
    response = Mock()
    response.status_code = status_code
    if status_code >= 400:
        http_err = requests.exceptions.HTTPError(f"{status_code} Error", response=response)
        response.raise_for_status.side_effect = http_err
    else:
        response.raise_for_status.return_value = None

    if json_error is not None:
        response.json.side_effect = json_error
    else:
        response.json.return_value = json_data
    return response


def test_fetch_books_success():
    payload = {
        "docs": [
            {
                "key": "/works/OL1W",
                "title": "  Clean Code  ",
                "author_name": ["Robert C. Martin", "Robert C. Martin"],
                "first_publish_year": 2008,
            },
            {
                "key": "/works/OL2W",
                "title": "Design Patterns",
                "author_name": ["Erich Gamma", "Richard Helm", "Ralph Johnson", "John Vlissides"],
                "first_publish_year": 1994,
            },
        ]
    }
    with patch("problem1_books.api_client.requests.get", return_value=_mock_response(payload)):
        books = api_client.fetch_books(query="software", limit=2)

    assert len(books) == 2
    assert books[0] == Book(
        title="Clean Code",
        author="Robert C. Martin",
        publication_year=2008,
        external_id="/works/OL1W",
    )
    assert books[1].author == "Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides"


def test_fetch_books_connection_failure():
    with patch(
        "problem1_books.api_client.requests.get",
        side_effect=requests.exceptions.ConnectionError("Network unreachable"),
    ):
        with pytest.raises(api_client.BookAPIError, match="connect"):
            api_client.fetch_books()


def test_fetch_books_timeout_and_http_error():
    with patch(
        "problem1_books.api_client.requests.get",
        side_effect=requests.exceptions.Timeout("Timed out"),
    ):
        with pytest.raises(api_client.BookAPIError, match="timed out"):
            api_client.fetch_books()

    with patch(
        "problem1_books.api_client.requests.get",
        return_value=_mock_response(status_code=503),
    ):
        with pytest.raises(api_client.BookAPIError, match="HTTP status 503"):
            api_client.fetch_books()


def test_fetch_books_invalid_json_and_unexpected_structure():
    with patch(
        "problem1_books.api_client.requests.get",
        return_value=_mock_response(json_error=ValueError("No JSON")),
    ):
        with pytest.raises(api_client.BookAPIError, match="invalid JSON"):
            api_client.fetch_books()

    with patch(
        "problem1_books.api_client.requests.get",
        return_value=_mock_response(json_data={"unexpected": []}),
    ):
        with pytest.raises(api_client.BookAPIError, match="'docs' list not found"):
            api_client.fetch_books()


def test_fetch_books_skips_malformed_and_handles_missing_fields():
    payload = {
        "docs": [
            {"key": "/works/OL10W", "title": "", "author_name": ["Someone"], "first_publish_year": 2020},
            {"key": "/works/OL11W", "title": "Bad Year Book", "first_publish_year": "not-a-year"},
            {"key": "/works/OL12W", "title": "Future Book", "first_publish_year": 3099},
            "not-a-dict",
            {"key": "/works/OL13W", "title": "Minimal Valid Book"},
        ]
    }
    with patch("problem1_books.api_client.requests.get", return_value=_mock_response(payload)):
        books = api_client.fetch_books()

    assert len(books) == 1
    assert books[0] == Book(
        title="Minimal Valid Book",
        author=None,
        publication_year=None,
        external_id="/works/OL13W",
    )


def test_database_insert_duplicate_and_retrieve(tmp_path):
    db_path = tmp_path / "test_books.db"
    conn = database.initialize_database(db_path)
    try:
        database.create_table(conn)
        sample_books = [
            Book(title="Clean Code", author="Robert C. Martin", publication_year=2008, external_id="/works/OL1W"),
            Book(title="Python Crash Course", author="Eric Matthes", publication_year=2015, external_id="/works/OL2W"),
        ]

        inserted, skipped = database.insert_books(conn, sample_books)
        assert (inserted, skipped) == (2, 0)

        # Re-insert same books + one new book
        more_books = [
            sample_books[0],
            Book(title="Fluent Python", author="Luciano Ramalho", publication_year=2015, external_id="/works/OL3W"),
        ]
        inserted2, skipped2 = database.insert_books(conn, more_books)
        assert (inserted2, skipped2) == (1, 1)

        stored = database.get_all_books(conn)
        assert len(stored) == 3
        assert [b.title for b in stored] == ["Clean Code", "Python Crash Course", "Fluent Python"]
        assert stored[0].id == 1
    finally:
        database.close_connection(conn)


def test_database_rollback_on_failure(tmp_path):
    db_path = tmp_path / "rollback_books.db"
    conn = database.initialize_database(db_path)
    try:
        database.create_table(conn)
        # First valid book followed by a failing insert_book call mid-transaction
        books = [
            Book(title="Valid First Book", author="Author A", publication_year=2020, external_id="/works/A"),
            Book(title="Failing Second Book", author="Author B", publication_year=2021, external_id="/works/B"),
        ]

        original_insert_book = database.insert_book

        def fail_on_second(connection, book, commit=True):
            if book.external_id == "/works/B":
                raise sqlite3.OperationalError("Simulated disk write failure")
            return original_insert_book(connection, book, commit=commit)

        with patch("problem1_books.database.insert_book", side_effect=fail_on_second):
            with pytest.raises(database.BookDatabaseError, match="rolled back"):
                database.insert_books(conn, books)

        stored = database.get_all_books(conn)
        assert stored == []
    finally:
        database.close_connection(conn)
