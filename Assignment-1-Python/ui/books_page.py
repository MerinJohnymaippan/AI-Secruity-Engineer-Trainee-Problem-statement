"""Streamlit page for Module 1: Books Management (Open Library API + SQLite)."""

import logging
from typing import Any, Dict, List

import streamlit as st

from problem1_books import config as books_config
from problem1_books.api_client import BookAPIError, fetch_books
from problem1_books.database import (
    BookDatabaseError,
    close_connection,
    create_table,
    get_all_books,
    initialize_database,
    insert_books,
)
from problem1_books.models import Book

logger = logging.getLogger(__name__)


def load_books_from_db() -> List[Book]:
    """Retrieve all stored book records from the existing SQLite database."""
    conn = None
    try:
        conn = initialize_database(books_config.DB_PATH)
        create_table(conn)
        return get_all_books(conn)
    finally:
        close_connection(conn)


def books_to_rows(books: List[Book]) -> List[Dict[str, Any]]:
    """Convert Book dataclasses into tabular dictionaries for display."""
    return [
        {
            "ID": book.id,
            "Title": book.title,
            "Author": book.author if book.author else "Unknown",
            "Publication Year": book.publication_year if book.publication_year is not None else "N/A",
            "External ID": book.external_id if book.external_id else "N/A",
            "Created At": book.created_at if book.created_at else "",
        }
        for book in books
    ]


def render_books_page() -> None:
    """Render the Books Management Streamlit view."""
    st.subheader("Books Management")
    st.caption(
        "Fetches book metadata from the Open Library REST API, normalizes records, "
        "and stores unique titles in SQLite (`books.db`)."
    )

    if "books_last_result" not in st.session_state:
        st.session_state["books_last_result"] = None

    with st.container(border=True):
        col_query, col_limit = st.columns([3, 1])
        with col_query:
            search_query = st.text_input(
                "Search Query",
                value=books_config.DEFAULT_SEARCH_QUERY,
                help="Search term sent to the Open Library Search API.",
            )
        with col_limit:
            book_limit = st.number_input(
                "Max Records",
                min_value=1,
                max_value=50,
                value=books_config.DEFAULT_BOOK_LIMIT,
                step=1,
            )

        btn_col1, btn_col2, _ = st.columns([1.2, 1.4, 2.4])
        fetch_clicked = btn_col1.button("Fetch Books", type="primary", use_container_width=True)
        refresh_clicked = btn_col2.button("Refresh Database View", use_container_width=True)

    if fetch_clicked:
        cleaned_query = search_query.strip()
        if not cleaned_query:
            st.error("Please enter a non-empty search query before fetching books.")
        else:
            conn = None
            try:
                with st.spinner("Fetching books from Open Library API and updating SQLite..."):
                    fetched_books = fetch_books(
                        query=cleaned_query,
                        limit=int(book_limit),
                        api_url=books_config.API_BASE_URL,
                    )
                    conn = initialize_database(books_config.DB_PATH)
                    create_table(conn)
                    inserted_count, skipped_count = insert_books(conn, fetched_books)

                st.session_state["books_last_result"] = {
                    "fetched": len(fetched_books),
                    "inserted": inserted_count,
                    "duplicates": skipped_count,
                    "query": cleaned_query,
                }
                if len(fetched_books) == 0:
                    st.warning("The API returned no valid book records for that query.")
                else:
                    st.success(
                        f"Fetched {len(fetched_books)} valid books: "
                        f"{inserted_count} newly inserted, {skipped_count} duplicates skipped."
                    )
            except BookAPIError as exc:
                logger.error("UI Books API error: %s", exc)
                st.error(f"API error: {exc}")
            except BookDatabaseError as exc:
                logger.error("UI Books database error: %s", exc)
                st.error("A database error occurred while storing books. Please check the logs.")
            except Exception as exc:
                logger.exception("Unexpected error in Books Management UI: %s", exc)
                st.error("An unexpected error occurred while fetching or storing books.")
            finally:
                close_connection(conn)

    if refresh_clicked:
        st.toast("Database view refreshed.")

    try:
        stored_books = load_books_from_db()
    except BookDatabaseError as exc:
        logger.error("Failed loading books from SQLite: %s", exc)
        st.error("Unable to read stored books from the SQLite database.")
        return
    except Exception as exc:
        logger.exception("Unexpected error loading books: %s", exc)
        st.error("An unexpected error occurred while loading the books table.")
        return

    last_result = st.session_state.get("books_last_result")
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Total Stored Books", len(stored_books))
    metric_col2.metric(
        "Newly Inserted (Last Fetch)",
        last_result["inserted"] if last_result else 0,
    )
    metric_col3.metric(
        "Duplicates Skipped (Last Fetch)",
        last_result["duplicates"] if last_result else 0,
    )

    st.markdown("#### Stored Books (`books.db`)")
    if not stored_books:
        st.info("No books are currently stored in the database. Click **Fetch Books** to load records.")
        return

    filter_text = st.text_input(
        "Filter table by title or author",
        placeholder="Type to filter displayed books...",
    ).strip().lower()

    rows = books_to_rows(stored_books)
    if filter_text:
        rows = [
            row
            for row in rows
            if filter_text in row["Title"].lower() or filter_text in row["Author"].lower()
        ]

    st.dataframe(rows, use_container_width=True, hide_index=True)
