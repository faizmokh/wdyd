"""Shared pytest fixtures for wdyd tests."""

import tempfile
from pathlib import Path

import pytest

from wdyd.db import Database


@pytest.fixture
def temp_db():
    """Provide a temporary database for testing.

    Creates a temporary SQLite database file, initializes it,
    and cleans up after the test completes.

    Yields:
        Database: An initialized database instance.
    """

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)

    db = Database(db_path)
    db.initialize()

    yield db

    db.close()
    db_path.unlink()


@pytest.fixture
def sample_entries():
    """Provide sample entry data for testing.

    Returns:
        list[dict]: Sample entries with various states and sections.
    """
    return [
        {
            "date": "2026-02-01",
            "section": "plan",
            "text": "Fix authentication bug",
            "done": False,
        },
        {
            "date": "2026-02-01",
            "section": "plan",
            "text": "Review PR #123",
            "done": True,
        },
        {
            "date": "2026-02-01",
            "section": "blocker",
            "text": "Waiting on API access",
            "done": False,
        },
    ]
