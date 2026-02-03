"""Unit tests for database module."""

from pathlib import Path

import pytest

from wdyd.db import Database


@pytest.fixture
def temp_db(tmp_path: Path) -> Database:
    """Create a temporary database for testing.

    Args:
        tmp_path: Pytest temporary directory.

    Returns:
        Initialized Database instance.
    """
    db_path = tmp_path / "test.db"
    db = Database(db_path)
    db.initialize()
    return db


@pytest.fixture
def db_with_entries(temp_db: Database) -> Database:
    """Create a temporary database with sample entries for testing.

    Args:
        temp_db: Temporary database fixture.

    Returns:
        Database instance with a plan entry added.
    """
    # Add a plan entry for testing moves
    temp_db.add_entry("2024-01-01", "plan", "Test plan entry")
    return temp_db


def test_database_initialization(tmp_path: Path) -> None:
    """Test database initialization creates tables and indexes."""
    db_path = tmp_path / "test.db"
    db = Database(db_path)
    db.initialize()

    assert db.conn is not None
    cursor = db.conn.cursor()

    # Check entries table exists
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='entries'"
    )
    assert cursor.fetchone() is not None

    # Check indexes exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
    indexes = {row[0] for row in cursor.fetchall()}
    assert "idx_date" in indexes
    assert "idx_section" in indexes

    db.close()


def test_database_close(temp_db: Database) -> None:
    """Test database connection closes properly."""
    temp_db.close()
    assert temp_db.conn is None


def test_add_entry(temp_db: Database) -> None:
    """Test adding an entry to the database."""
    entry_id = temp_db.add_entry(
        date="2026-02-01", section="plan", text="Fix the bug", done=False
    )

    assert entry_id is not None
    assert entry_id > 0

    # Verify entry was added
    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 1
    assert entries[0]["text"] == "Fix the bug"
    assert entries[0]["section"] == "plan"
    assert entries[0]["done"] == 0  # SQLite returns 0/1 for boolean


def test_add_entry_with_done_true(temp_db: Database) -> None:
    """Test adding an entry with done=True."""
    temp_db.add_entry(
        date="2026-02-01", section="plan", text="Complete task", done=True
    )

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 1
    assert entries[0]["done"] == 1


def test_add_entry_without_connection() -> None:
    """Test that add_entry raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.add_entry("2026-02-01", "plan", "Test")


def test_get_entries_by_date(temp_db: Database) -> None:
    """Test retrieving entries for a specific date."""
    temp_db.add_entry("2026-02-01", "plan", "Task 1")
    temp_db.add_entry("2026-02-01", "blocker", "Blocker 1")
    temp_db.add_entry("2026-02-02", "plan", "Task 2")

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 2

    entries = temp_db.get_entries_by_date("2026-02-02")
    assert len(entries) == 1


def test_get_entries_by_date_and_section(temp_db: Database) -> None:
    """Test retrieving entries filtered by date and section."""
    temp_db.add_entry("2026-02-01", "plan", "Task 1")
    temp_db.add_entry("2026-02-01", "blocker", "Blocker 1")
    temp_db.add_entry("2026-02-01", "plan", "Task 2")

    entries = temp_db.get_entries_by_date("2026-02-01", "plan")
    assert len(entries) == 2
    assert all(e["section"] == "plan" for e in entries)

    entries = temp_db.get_entries_by_date("2026-02-01", "blocker")
    assert len(entries) == 1
    assert entries[0]["section"] == "blocker"


def test_get_entries_empty_result(temp_db: Database) -> None:
    """Test getting entries returns empty list for date with no entries."""
    entries = temp_db.get_entries_by_date("2026-02-01")
    assert entries == []


def test_get_entries_without_connection() -> None:
    """Test that get_entries raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.get_entries_by_date("2026-02-01")


def test_update_entry(temp_db: Database) -> None:
    """Test updating an entry's text."""
    entry_id = temp_db.add_entry("2026-02-01", "plan", "Original text")

    temp_db.update_entry(entry_id, "Updated text")

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 1
    assert entries[0]["text"] == "Updated text"


def test_update_entry_without_connection() -> None:
    """Test that update_entry raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.update_entry(1, "New text")


def test_delete_entry(temp_db: Database) -> None:
    """Test deleting an entry."""
    entry_id = temp_db.add_entry("2026-02-01", "plan", "To be deleted")

    temp_db.delete_entry(entry_id)

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 0


def test_delete_entry_without_connection() -> None:
    """Test that delete_entry raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.delete_entry(1)


def test_toggle_done(temp_db: Database) -> None:
    """Test toggling the done status of an entry."""
    entry_id = temp_db.add_entry("2026-02-01", "plan", "Task", done=False)

    # Toggle to done
    temp_db.toggle_done(entry_id)
    entries = temp_db.get_entries_by_date("2026-02-01")
    assert entries[0]["done"] == 1

    # Toggle back to not done
    temp_db.toggle_done(entry_id)
    entries = temp_db.get_entries_by_date("2026-02-01")
    assert entries[0]["done"] == 0


def test_toggle_done_without_connection() -> None:
    """Test that toggle_done raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.toggle_done(1)


def test_clear_section(temp_db: Database) -> None:
    """Test clearing all entries in a section."""
    temp_db.add_entry("2026-02-01", "plan", "Task 1")
    temp_db.add_entry("2026-02-01", "plan", "Task 2")
    temp_db.add_entry("2026-02-01", "blocker", "Blocker 1")

    temp_db.clear_section("2026-02-01", "plan")

    # Plan entries should be gone
    plan_entries = temp_db.get_entries_by_date("2026-02-01", "plan")
    assert len(plan_entries) == 0

    # Blocker entries should remain
    blocker_entries = temp_db.get_entries_by_date("2026-02-01", "blocker")
    assert len(blocker_entries) == 1


def test_clear_section_without_connection() -> None:
    """Test that clear_section raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.clear_section("2026-02-01", "plan")


def test_entries_ordered_by_id(temp_db: Database) -> None:
    """Test that entries are returned in insertion order (by id)."""
    temp_db.add_entry("2026-02-01", "plan", "First")
    temp_db.add_entry("2026-02-01", "plan", "Second")
    temp_db.add_entry("2026-02-01", "plan", "Third")

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert entries[0]["text"] == "First"
    assert entries[1]["text"] == "Second"
    assert entries[2]["text"] == "Third"


def test_row_factory_returns_dict_like_rows(temp_db: Database) -> None:
    """Test that database returns Row objects that support dict-like access."""
    temp_db.add_entry("2026-02-01", "plan", "Test task")

    entries = temp_db.get_entries_by_date("2026-02-01")
    assert len(entries) == 1

    # Test accessing columns as dict keys
    entry = entries[0]
    assert entry["text"] == "Test task"
    assert entry["date"] == "2026-02-01"
    assert entry["section"] == "plan"


def test_move_entry_plan_to_blocker(db_with_entries: Database) -> None:
    """Test moving an entry from plan to blocker section."""
    # Setup - get an entry from plan
    plan_entries = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    entry_id = plan_entries[0]["id"]

    # Act
    db_with_entries.move_entry(entry_id, "blocker")

    # Assert - entry moved to blocker
    blocker_entries = db_with_entries.get_entries_by_date("2024-01-01", "blocker")
    assert len(blocker_entries) == 1
    assert blocker_entries[0]["id"] == entry_id
    assert blocker_entries[0]["section"] == "blocker"

    # And removed from plan
    plan_after = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    assert len(plan_after) == 0


def test_move_entry_blocker_to_plan(db_with_entries: Database) -> None:
    """Test moving an entry from blocker to plan section."""
    # Add a blocker entry
    entry_id = db_with_entries.add_entry("2024-01-01", "blocker", "Test blocker")

    # Act
    db_with_entries.move_entry(entry_id, "plan")

    # Assert
    plan_entries = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    # Should have 2 plan entries now (original from fixture + moved entry)
    assert len(plan_entries) == 2
    # Find the moved entry
    moved_entry = next(e for e in plan_entries if e["id"] == entry_id)
    assert moved_entry["section"] == "plan"


def test_move_entry_nonexistent_id(db_with_entries: Database) -> None:
    """Test moving a non-existent entry does nothing."""
    # Should not raise - just no-op
    db_with_entries.move_entry(9999, "blocker")
    # If we get here without exception, test passes


def test_move_entry_without_connection() -> None:
    """Test that move_entry raises error when database not initialized."""
    db = Database(Path("/tmp/test.db"))

    with pytest.raises(RuntimeError, match="Database not initialized"):
        db.move_entry(1, "blocker")
