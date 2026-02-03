"""Database module for wdyd application.

Handles SQLite database operations for storing work entries.
"""

import sqlite3
from pathlib import Path


class Database:
    """SQLite database handler for work entries.

    Manages connection, initialization, and CRUD operations for
    the wdyd application database.

    Attributes:
        db_path: Path to the SQLite database file.
        conn: Active database connection.
    """

    def __init__(self, db_path: Path) -> None:
        """Initialize database handler.

        Args:
            db_path: Path to the SQLite database file.
        """
        self.db_path = db_path
        self.conn: sqlite3.Connection | None = None

    def initialize(self) -> None:
        """Initialize database connection and create tables if needed.

        Creates the entries table and indexes if they don't exist.
        """
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        cursor = self.conn.cursor()

        # Create entries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY,
                date TEXT NOT NULL,
                section TEXT NOT NULL,
                text TEXT NOT NULL,
                done BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_date ON entries(date)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_section ON entries(date, section)
        """)

        self.conn.commit()

    def close(self) -> None:
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None

    def add_entry(self, date: str, section: str, text: str, done: bool = False) -> int:
        """Add a new entry to the database.

        Args:
            date: Date in ISO format (YYYY-MM-DD).
            section: Section type ('plan' or 'blocker').
            text: Entry text content.
            done: Whether the entry is marked as done.

        Returns:
            The ID of the newly created entry.

        Raises:
            sqlite3.Error: If database operation fails.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute(
            """
            INSERT INTO entries (date, section, text, done)
            VALUES (?, ?, ?, ?)
        """,
            (date, section, text, done),
        )
        self.conn.commit()
        # lastrowid is guaranteed to be set after INSERT
        if cursor.lastrowid is None:
            raise RuntimeError("Failed to get inserted row ID")
        return cursor.lastrowid

    def get_entries_by_date(
        self, date: str, section: str | None = None
    ) -> list[sqlite3.Row]:
        """Get all entries for a specific date.

        Args:
            date: Date in ISO format (YYYY-MM-DD).
            section: Optional section filter ('plan' or 'blocker').

        Returns:
            List of entries as Row objects.

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        if section:
            cursor.execute(
                """
                SELECT * FROM entries
                WHERE date = ? AND section = ?
                ORDER BY id
            """,
                (date, section),
            )
        else:
            cursor.execute(
                """
                SELECT * FROM entries
                WHERE date = ?
                ORDER BY id
            """,
                (date,),
            )
        return cursor.fetchall()

    def update_entry(self, entry_id: int, text: str) -> None:
        """Update the text of an existing entry.

        Args:
            entry_id: ID of the entry to update.
            text: New text content.

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE entries SET text = ? WHERE id = ?",
            (text, entry_id),
        )
        self.conn.commit()

    def delete_entry(self, entry_id: int) -> None:
        """Delete an entry from the database.

        Args:
            entry_id: ID of the entry to delete.

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM entries WHERE id = ?", (entry_id,))
        self.conn.commit()

    def toggle_done(self, entry_id: int) -> None:
        """Toggle the done status of an entry.

        Args:
            entry_id: ID of the entry to toggle.

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE entries SET done = NOT done WHERE id = ?",
            (entry_id,),
        )
        self.conn.commit()

    def move_entry(self, entry_id: int, new_section: str) -> None:
        """Move an entry to a different section.

        Args:
            entry_id: ID of the entry to move.
            new_section: Destination section ('plan' or 'blocker').

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE entries SET section = ? WHERE id = ?",
            (new_section, entry_id),
        )
        self.conn.commit()

    def clear_section(self, date: str, section: str) -> None:
        """Clear all entries for a specific date and section.

        Args:
            date: Date in ISO format (YYYY-MM-DD).
            section: Section type ('plan' or 'blocker').

        Raises:
            RuntimeError: If database is not initialized.
        """
        if not self.conn:
            raise RuntimeError("Database not initialized")

        cursor = self.conn.cursor()
        cursor.execute(
            "DELETE FROM entries WHERE date = ? AND section = ?",
            (date, section),
        )
        self.conn.commit()
