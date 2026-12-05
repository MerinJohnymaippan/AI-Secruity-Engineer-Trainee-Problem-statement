"""SQLite database management for Problem 1 (Books)."""

import logging
import sqlite3
from pathlib import Path
from typing import Iterable, List, Optional, Tuple, Union

try:
    from . import config
    from .models import Book
except ImportError:
    import config
    from models import Book

logger = logging.getLogger(__name__)


class BookDatabaseError(Exception):
    """Raised when a SQLite database operation fails."""


def initialize_database(db_path: Union[str, Path] = config.DB_PATH) -> sqlite3.Connection:
    """Open a connection to the SQLite database and ensure parent directories exist."""
    path = Path(db_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        logger.info("Connected to SQLite database at %s", path)
        return conn
    except (OSError, sqlite3.Error) as exc:
        logger.error("Failed to initialize database at %s: %s", path, exc)
        raise BookDatabaseError(f"Database initialization failed: {exc}") from exc


def create_table(conn: sqlite3.Connection) -> None:
    """Create the books table if it does not already exist."""
    create_sql = """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT,
            publication_year INTEGER,
            external_id TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """
    try:
        conn.execute(create_sql)
        conn.commit()
        logger.info("Ensured 'books' table exists")
    except sqlite3.Error as exc:
        conn.rollback()
        logger.error("Failed to create 'books' table: %s", exc)
        raise BookDatabaseError(f"Table creation failed: {exc}") from exc


def _book_exists(conn: sqlite3.Connection, book: Book) -> bool:
    """Check whether a book already exists using external_id or fallback attributes."""
    if book.external_id:
        row = conn.execute(
            "SELECT 1 FROM books WHERE external_id = ? LIMIT 1;",
            (book.external_id,),
        ).fetchone()
        return row is not None

    row = conn.execute(
        """
        SELECT 1 FROM books
        WHERE title = ?
          AND author IS ?
          AND publication_year IS ?
        LIMIT 1;
        """,
        (book.title, book.author, book.publication_year),
    ).fetchone()
    return row is not None


def insert_book(
    conn: sqlite3.Connection,
    book: Book,
    commit: bool = True,
) -> bool:
    """Insert a single book if it is not already stored.

    Returns True if inserted, False if skipped as a duplicate.
    """
    insert_sql = """
        INSERT INTO books (title, author, publication_year, external_id)
        VALUES (?, ?, ?, ?);
    """
    try:
        if _book_exists(conn, book):
            logger.warning("Skipping duplicate book: %r (external_id=%r)", book.title, book.external_id)
            return False

        conn.execute(
            insert_sql,
            (book.title, book.author, book.publication_year, book.external_id),
        )
        if commit:
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        if commit:
            conn.rollback()
        logger.warning("Duplicate constraint triggered for book: %r", book.title)
        return False
    except sqlite3.Error as exc:
        if commit:
            conn.rollback()
        logger.error("Database error inserting book %r: %s", book.title, exc)
        raise BookDatabaseError(f"Failed to insert book {book.title!r}: {exc}") from exc


def insert_books(conn: sqlite3.Connection, books: Iterable[Book]) -> Tuple[int, int]:
    """Insert multiple books inside a single transaction with rollback on failure.

    Returns:
        Tuple of (newly_inserted_count, duplicates_skipped_count).
    """
    inserted = 0
    skipped = 0
    try:
        conn.execute("BEGIN;")
        for book in books:
            if insert_book(conn, book, commit=False):
                inserted += 1
            else:
                skipped += 1
        conn.commit()
        logger.info("Transaction committed: %d inserted, %d duplicates skipped", inserted, skipped)
        return inserted, skipped
    except (sqlite3.Error, BookDatabaseError) as exc:
        conn.rollback()
        logger.error("Transaction rolled back due to database failure: %s", exc)
        raise BookDatabaseError(f"Book batch insert failed and was rolled back: {exc}") from exc


def get_all_books(conn: sqlite3.Connection) -> List[Book]:
    """Retrieve all stored books ordered by ascending database ID."""
    select_sql = """
        SELECT id, title, author, publication_year, external_id, created_at
        FROM books
        ORDER BY id ASC;
    """
    try:
        rows = conn.execute(select_sql).fetchall()
        return [
            Book(
                id=row["id"],
                title=row["title"],
                author=row["author"],
                publication_year=row["publication_year"],
                external_id=row["external_id"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
    except sqlite3.Error as exc:
        logger.error("Failed to retrieve books from database: %s", exc)
        raise BookDatabaseError(f"Failed to retrieve books: {exc}") from exc


def close_connection(conn: Optional[sqlite3.Connection]) -> None:
    """Safely close a SQLite connection if open."""
    if conn is not None:
        try:
            conn.close()
            logger.info("Closed SQLite database connection")
        except sqlite3.Error as exc:
            logger.error("Error while closing database connection: %s", exc)
