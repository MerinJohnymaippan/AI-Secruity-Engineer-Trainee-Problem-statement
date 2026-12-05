"""Entry point for Problem 1: Fetch books from REST API, store in SQLite, and display."""

import argparse
import logging
import sys
from pathlib import Path
from typing import Sequence

try:
    from . import config
    from .api_client import BookAPIError, fetch_books
    from .database import (
        BookDatabaseError,
        close_connection,
        create_table,
        get_all_books,
        initialize_database,
        insert_books,
    )
    from .models import Book
except ImportError:
    import config
    from api_client import BookAPIError, fetch_books
    from database import (
        BookDatabaseError,
        close_connection,
        create_table,
        get_all_books,
        initialize_database,
        insert_books,
    )
    from models import Book


def configure_logging() -> None:
    """Configure application logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def format_books_table(books: Sequence[Book]) -> str:
    """Format book records from SQLite as a readable table."""
    lines = ["BOOK DATABASE"]
    headers = ("ID", "TITLE", "AUTHOR", "PUBLICATION YEAR")

    rows = [
        (
            str(book.id if book.id is not None else "-"),
            book.title,
            book.author if book.author else "Unknown",
            str(book.publication_year if book.publication_year is not None else "N/A"),
        )
        for book in books
    ]

    widths = [len(h) for h in headers]
    for row in rows:
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))

    header_line = " | ".join(headers[i].ljust(widths[i]) for i in range(len(headers)))
    lines.append(header_line)
    lines.append("-" * len(header_line))

    if not rows:
        lines.append("(No records found)")
    else:
        for row in rows:
            lines.append(" | ".join(row[i].ljust(widths[i]) for i in range(len(row))))

    return "\n".join(lines)


def run(query: str, limit: int, db_path: Path) -> int:
    """Execute the Problem 1 workflow and return an exit status code."""
    try:
        books = fetch_books(query=query, limit=limit)
    except (BookAPIError, ValueError) as exc:
        print(f"Error fetching books from API: {exc}", file=sys.stderr)
        return 1

    conn = None
    try:
        conn = initialize_database(db_path)
        create_table(conn)
        inserted_count, skipped_count = insert_books(conn, books)
        stored_books = get_all_books(conn)
    except BookDatabaseError as exc:
        print(f"Database error: {exc}", file=sys.stderr)
        return 1
    finally:
        close_connection(conn)

    print()
    print(format_books_table(stored_books))
    print()
    print(f"Total records: {len(stored_books)}")
    print(f"Newly inserted: {inserted_count}")
    print(f"Duplicates skipped: {skipped_count}")
    return 0


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Fetch books from Open Library API and store them in SQLite."
    )
    parser.add_argument(
        "--query",
        default=config.DEFAULT_SEARCH_QUERY,
        help=f"Search query for Open Library (default: {config.DEFAULT_SEARCH_QUERY!r})",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=config.DEFAULT_BOOK_LIMIT,
        help=f"Maximum number of books to fetch (default: {config.DEFAULT_BOOK_LIMIT})",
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
    return run(query=args.query, limit=args.limit, db_path=args.db_path)


if __name__ == "__main__":
    sys.exit(main())
