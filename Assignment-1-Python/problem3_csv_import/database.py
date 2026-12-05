"""SQLite database operations for Problem 3 (CSV User Import)."""

from dataclasses import dataclass
import logging
from pathlib import Path
import sqlite3
from typing import List, Optional, Union

try:
    from . import config
except ImportError:
    import config

logger = logging.getLogger(__name__)


class UserDatabaseError(Exception):
    """Raised when a SQLite database operation fails."""


@dataclass(frozen=True)
class StoredUser:
    """Represents a user record retrieved from SQLite."""

    id: int
    name: str
    email: str
    created_at: str


def initialize_database(db_path: Union[str, Path] = config.DB_PATH) -> sqlite3.Connection:
    """Open a SQLite database connection, creating parent directories if needed."""
    path = Path(db_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        conn.row_factory = sqlite3.Row
        logger.info("Connected to SQLite database at %s", path)
        return conn
    except (OSError, sqlite3.Error) as exc:
        logger.error("Failed to initialize database at %s: %s", path, exc)
        raise UserDatabaseError(f"Database initialization failed: {exc}") from exc


def create_table(conn: sqlite3.Connection) -> None:
    """Create the users table if it does not already exist."""
    create_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """
    try:
        conn.execute(create_sql)
        conn.commit()
        logger.info("Ensured 'users' table exists")
    except sqlite3.Error as exc:
        conn.rollback()
        logger.error("Failed to create 'users' table: %s", exc)
        raise UserDatabaseError(f"Table creation failed: {exc}") from exc


def email_exists(conn: sqlite3.Connection, normalized_email: str) -> bool:
    """Return True if a user with the normalized email already exists in SQLite."""
    try:
        row = conn.execute(
            "SELECT 1 FROM users WHERE LOWER(email) = ? LIMIT 1;",
            (normalized_email.strip().lower(),),
        ).fetchone()
        return row is not None
    except sqlite3.Error as exc:
        logger.error("Failed checking duplicate email: %s", exc)
        raise UserDatabaseError(f"Duplicate check failed: {exc}") from exc


def insert_user(
    conn: sqlite3.Connection,
    name: str,
    normalized_email: str,
) -> bool:
    """Insert a user inside a transaction, rolling back on failure.

    Returns True if inserted, False if skipped due to an existing email.
    """
    insert_sql = "INSERT INTO users (name, email) VALUES (?, ?);"
    try:
        if email_exists(conn, normalized_email):
            return False

        conn.execute(insert_sql, (name, normalized_email))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        return False
    except sqlite3.Error as exc:
        conn.rollback()
        logger.error("Database error inserting user: %s", exc)
        raise UserDatabaseError(f"Failed to insert user: {exc}") from exc


def get_all_users(conn: sqlite3.Connection) -> List[StoredUser]:
    """Retrieve all stored users ordered by ascending ID."""
    select_sql = """
        SELECT id, name, email, created_at
        FROM users
        ORDER BY id ASC;
    """
    try:
        rows = conn.execute(select_sql).fetchall()
        return [
            StoredUser(
                id=row["id"],
                name=row["name"],
                email=row["email"],
                created_at=row["created_at"],
            )
            for row in rows
        ]
    except sqlite3.Error as exc:
        logger.error("Failed to retrieve users from database: %s", exc)
        raise UserDatabaseError(f"Failed to retrieve users: {exc}") from exc


def close_connection(conn: Optional[sqlite3.Connection]) -> None:
    """Safely close a SQLite connection if open."""
    if conn is not None:
        try:
            conn.close()
            logger.info("Closed SQLite database connection")
        except sqlite3.Error as exc:
            logger.error("Error while closing database connection: %s", exc)
