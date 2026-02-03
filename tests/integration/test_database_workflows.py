"""Integration tests for database workflows.

Tests database operations integrated with the app lifecycle.
"""

from datetime import date, timedelta
from pathlib import Path

import pytest

from wdyd.app import WdydApp


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Create a temporary database path.

    Args:
        tmp_path: Pytest temporary directory.

    Returns:
        Path to temporary database file.
    """
    return tmp_path / "test.db"


@pytest.mark.asyncio
async def test_database_initialized_on_mount(db_path: Path) -> None:
    """Test that database is initialized when app mounts.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Assert: database connection exists
        assert app.db.conn is not None

        # Assert: tables exist
        cursor = app.db.conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='entries'"
        )
        assert cursor.fetchone() is not None


@pytest.mark.asyncio
async def test_database_closed_on_shutdown(db_path: Path) -> None:
    """Test that database connection is closed on app shutdown.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Verify database is open during app lifecycle
        assert app.db.conn is not None

        # Manually call shutdown to test cleanup
        app.on_shutdown()

        # Assert: connection is closed
        assert app.db.conn is None


@pytest.mark.asyncio
async def test_entries_persist_across_dates(db_path: Path) -> None:
    """Test that entries for different dates don't interfere.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    yesterday = date.today() - timedelta(days=1)

    async with app.run_test():
        # Add entry for today
        app.handle_command("plan", "Today's task")

        # Navigate to yesterday (can't navigate to tomorrow due to max_date constraint)
        app.action_navigate_left()

        # Add entry for yesterday
        app.handle_command("plan", "Yesterday's task")

        # Navigate back to today
        app.action_navigate_right()

        # Assert: today has one entry
        today_entries = app.db.get_entries_by_date(date.today().isoformat(), "plan")
        assert len(today_entries) == 1
        assert today_entries[0]["text"] == "Today's task"

        # Assert: yesterday has one entry
        yesterday_entries = app.db.get_entries_by_date(yesterday.isoformat(), "plan")
        assert len(yesterday_entries) == 1
        assert yesterday_entries[0]["text"] == "Yesterday's task"


@pytest.mark.asyncio
async def test_rm_command_deletes_by_number(db_path: Path) -> None:
    """Test that 'rm' command deletes entry by display number.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Add three entries
        app.handle_command("plan", "Task 1")
        app.handle_command("plan", "Task 2")
        app.handle_command("plan", "Task 3")

        # Verify all three exist
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 3

        # Delete task 2
        app.handle_command("rm", "2")

        # Assert: only two remain
        remaining = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(remaining) == 2
        assert [e["text"] for e in remaining] == ["Task 1", "Task 3"]


@pytest.mark.asyncio
async def test_rm_with_invalid_number_does_nothing(db_path: Path) -> None:
    """Test that 'rm' with invalid number doesn't delete anything.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Task 1")

        # Try to delete with invalid number
        app.handle_command("rm", "invalid")

        # Assert: entry still exists
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 1


@pytest.mark.asyncio
async def test_rm_with_out_of_range_number_does_nothing(db_path: Path) -> None:
    """Test that 'rm' with out of range number doesn't delete anything.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Task 1")

        # Try to delete entry 999 (doesn't exist)
        app.handle_command("rm", "999")

        # Assert: entry still exists
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 1


@pytest.mark.asyncio
async def test_clear_with_invalid_section_does_nothing(db_path: Path) -> None:
    """Test that clear with invalid section name doesn't delete entries.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Task 1")
        app.handle_command("blocker", "Blocker 1")

        # Try to clear invalid section
        app.handle_command("clear", "invalid")

        # Assert: all entries still exist
        plan_entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        blocker_entries = app.db.get_entries_by_date(
            app.selected_date.isoformat(), "blocker"
        )
        assert len(plan_entries) == 1
        assert len(blocker_entries) == 1


@pytest.mark.asyncio
async def test_toggle_done_persists_in_database(db_path: Path) -> None:
    """Test that toggle done status persists across page reloads.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Add entry and toggle done
        app.handle_command("plan", "Task")
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        entry_id = entries[0]["id"]

        app.handle_entry_action("toggle", entry_id)

        # Reload entries
        app.load_entries()

        # Assert: entry is still marked as done
        updated = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert updated[0]["done"] == 1


@pytest.mark.asyncio
async def test_multiple_toggle_done_switches_state(db_path: Path) -> None:
    """Test that toggling done multiple times switches state.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Task")
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        entry_id = entries[0]["id"]

        # Toggle on
        app.handle_entry_action("toggle", entry_id)
        updated = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert updated[0]["done"] == 1

        # Toggle off
        app.handle_entry_action("toggle", entry_id)
        updated = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert updated[0]["done"] == 0


@pytest.mark.asyncio
async def test_row_to_entry_converts_database_row(db_path: Path) -> None:
    """Test that row_to_entry correctly converts database rows.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Test task")

        # Get raw row from database
        rows = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        raw_row = rows[0]

        # Convert to Entry model
        entry = app.row_to_entry(raw_row)

        # Assert: conversion worked
        assert entry.id == raw_row["id"]
        assert entry.date == raw_row["date"]
        assert entry.section == raw_row["section"]
        assert entry.text == raw_row["text"]
        assert entry.done is False  # New entries default to not done
        assert isinstance(entry.created_at, date)


@pytest.mark.asyncio
async def test_unknown_command_is_ignored(db_path: Path) -> None:
    """Test that unknown commands are silently ignored.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # This should not raise an error
        app.handle_command("unknown", "arguments")

        # No entries should be created
        entries = app.db.get_entries_by_date(app.selected_date.isoformat())
        assert len(entries) == 0
