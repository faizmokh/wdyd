"""Integration tests for WdydApp command workflows.

Tests the full flow from user commands through the app to database persistence.
"""

from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

from wdyd.app import WdydApp
from wdyd.widgets.entry_list import EntryList


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """Create a temporary database path.

    Args:
        tmp_path: Pytest temporary directory.

    Returns:
        Path to temporary database file.
    """
    return tmp_path / "test.db"


@pytest.fixture
async def app_with_entries(db_path: Path) -> WdydApp:
    """Create an app instance with entries for testing.

    Args:
        db_path: Path to temporary database file.

    Yields:
        WdydApp: Running app instance initialized for testing.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        yield app


@pytest.mark.asyncio
async def test_plan_command_adds_entry_to_database(db_path: Path) -> None:
    """Test that the 'plan' command adds an entry to the database.

    This is an integration test verifying the full workflow:
    1. User enters a plan command
    2. App processes the command
    3. Entry is persisted to database
    4. Entry is loaded back into the UI

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Act: handle a plan command
        app.handle_command("plan", "Fix authentication bug")

        # Assert: verify entry is in database
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 1
        assert entries[0]["text"] == "Fix authentication bug"
        assert entries[0]["section"] == "plan"

        # Assert: verify entry is loaded into the UI
        plan_lists = app.query(EntryList)
        plan_list = next(wl for wl in plan_lists if wl.section == "plan")
        assert len(plan_list.entries) == 1
        assert plan_list.entries[0].text == "Fix authentication bug"


@pytest.mark.asyncio
async def test_blocker_command_adds_entry_to_database(db_path: Path) -> None:
    """Test that the 'blocker' command adds an entry to the database.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("blocker", "Waiting on API access")

        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "blocker")
        assert len(entries) == 1
        assert entries[0]["text"] == "Waiting on API access"
        assert entries[0]["section"] == "blocker"


@pytest.mark.asyncio
async def test_multiple_plan_commands_add_multiple_entries(db_path: Path) -> None:
    """Test that multiple plan commands create multiple entries.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "Task 1")
        app.handle_command("plan", "Task 2")
        app.handle_command("plan", "Task 3")

        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 3
        assert [e["text"] for e in entries] == ["Task 1", "Task 2", "Task 3"]


@pytest.mark.asyncio
async def test_empty_command_text_does_not_add_entry(db_path: Path) -> None:
    """Test that empty command text does not add an entry.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        app.handle_command("plan", "   ")

        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 0


@pytest.mark.asyncio
async def test_clear_command_removes_all_entries_from_section(db_path: Path) -> None:
    """Test that the 'clear' command removes all entries from a section.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Setup: add some entries
        app.handle_command("plan", "Task 1")
        app.handle_command("plan", "Task 2")
        app.handle_command("blocker", "Blocker 1")

        # Verify entries exist
        plan_entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(plan_entries) == 2

        # Act: clear plan section
        app.handle_command("clear", "plan")

        # Assert: plan entries are gone
        plan_entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(plan_entries) == 0

        # Assert: blocker entries still exist
        blocker_entries = app.db.get_entries_by_date(
            app.selected_date.isoformat(), "blocker"
        )
        assert len(blocker_entries) == 1


@pytest.mark.asyncio
async def test_toggle_done_entry_action(db_path: Path) -> None:
    """Test that toggling done status updates the database.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Setup: add an entry
        app.handle_command("plan", "Task to complete")
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        entry_id = entries[0]["id"]

        # Act: toggle done status
        app.handle_entry_action("toggle", entry_id)

        # Assert: entry is now marked as done
        updated_entries = app.db.get_entries_by_date(
            app.selected_date.isoformat(), "plan"
        )
        assert updated_entries[0]["done"] == 1


@pytest.mark.asyncio
async def test_delete_entry_action_removes_from_database(db_path: Path) -> None:
    """Test that deleting an entry removes it from the database.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Setup: add two entries
        app.handle_command("plan", "Task to keep")
        app.handle_command("plan", "Task to delete")
        entries = app.db.get_entries_by_date(app.selected_date.isoformat(), "plan")
        assert len(entries) == 2

        # Act: delete the second entry
        entry_id = entries[1]["id"]
        app.handle_entry_action("delete", entry_id)

        # Assert: only one entry remains
        remaining_entries = app.db.get_entries_by_date(
            app.selected_date.isoformat(), "plan"
        )
        assert len(remaining_entries) == 1
        assert remaining_entries[0]["text"] == "Task to keep"


@pytest.mark.asyncio
async def test_navigate_left_decrements_selected_date(db_path: Path) -> None:
    """Test that navigating left decrements the selected date.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    original_date = app.selected_date

    async with app.run_test():
        app.action_navigate_left()

        assert app.selected_date == original_date - __import__("datetime").timedelta(
            days=1
        )


@pytest.mark.asyncio
async def test_jump_to_today_sets_selected_date_to_today(db_path: Path) -> None:
    """Test that jumping to today sets the selected date correctly.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        # Navigate away from today (use left navigation since right is blocked on today)
        app.action_navigate_left()
        app.action_navigate_left()
        assert app.selected_date != date.today()

        # Act: jump to today
        app.action_jump_to_today()

        # Assert: back to today
        assert app.selected_date == date.today()


@pytest.mark.asyncio
async def test_switch_section_toggles_focused_section(db_path: Path) -> None:
    """Test that switching section toggles the focused section.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test():
        assert app.focused_section == "plan"

        app.action_switch_section()

        assert app.focused_section == "blocker"

        app.action_switch_section()

        assert app.focused_section == "plan"


@pytest.mark.asyncio
async def test_quit_command_calls_exit(db_path: Path) -> None:
    """Test that the quit command calls the exit method.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    # Mock the exit method to avoid actually exiting during test
    app.exit = Mock()

    async with app.run_test():
        app.handle_command("quit", "")

        # Verify exit was called
        app.exit.assert_called_once()


@pytest.mark.asyncio
async def test_move_entry_plan_to_blocker(app_with_entries: WdydApp) -> None:
    """Test moving an entry from plan to blocker via keyboard action.

    Args:
        app_with_entries: App instance initialized for testing.
    """
    app = app_with_entries

    # Add a plan entry
    app.add_entry("plan", "Item to move")

    # Get the entry ID
    plan_list = app.query_one("#plan-list", EntryList)
    entry_id = plan_list.entries[0].id

    # Act - trigger move action
    app.action_move_entry()

    # Assert - entry now in blocker list
    blocker_list = app.query_one("#blocker-list", EntryList)
    assert len(blocker_list.entries) == 1
    assert blocker_list.entries[0].id == entry_id
    assert blocker_list.entries[0].section == "blocker"

    # And removed from plan
    assert len(plan_list.entries) == 0

    # Focus switched to blocker
    assert app.focused_section == "blocker"


@pytest.mark.asyncio
async def test_move_entry_blocker_to_plan(app_with_entries: WdydApp) -> None:
    """Test moving an entry from blocker to plan.

    Args:
        app_with_entries: App instance initialized for testing.
    """
    app = app_with_entries

    # Add a blocker entry
    app.add_entry("blocker", "Blocker to move")

    # Switch focus to blocker
    app.focused_section = "blocker"

    # Act
    app.action_move_entry()

    # Assert - now in plan
    plan_list = app.query_one("#plan-list", EntryList)
    assert len(plan_list.entries) == 1
    assert plan_list.entries[0].section == "plan"

    # Focus switched to plan
    assert app.focused_section == "plan"


@pytest.mark.asyncio
async def test_move_entry_disabled_on_past_date(app_with_entries: WdydApp) -> None:
    """Test that move is silently ignored for past dates.

    Args:
        app_with_entries: App instance initialized for testing.
    """
    app = app_with_entries

    # Add a plan entry
    app.add_entry("plan", "Should not move")

    # Set date to past
    app.selected_date = date(2024, 1, 1)

    # Act - should be silently ignored
    app.action_move_entry()

    # Assert - entry still in plan
    plan_list = app.query_one("#plan-list", EntryList)
    assert len(plan_list.entries) == 1

    # Focus did not change
    assert app.focused_section == "plan"


@pytest.mark.asyncio
async def test_navigate_right_blocked_on_today(db_path: Path) -> None:
    """Test that navigating right from today is blocked (no future days).

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    today = date.today()

    async with app.run_test():
        # Start on today
        assert app.selected_date == today

        # Try to navigate to tomorrow
        app.action_navigate_right()

        # Assert: should still be on today (blocked)
        assert app.selected_date == today


@pytest.mark.asyncio
async def test_navigate_left_from_today_works(db_path: Path) -> None:
    """Test that navigating left from today still works.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    today = date.today()
    yesterday = today - timedelta(days=1)

    async with app.run_test():
        # Navigate to yesterday
        app.action_navigate_left()

        # Assert: should be on yesterday
        assert app.selected_date == yesterday


@pytest.mark.asyncio
async def test_navigate_on_past_date_allows_both_directions(db_path: Path) -> None:
    """Test that on past dates, both directions work (until hitting today).

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    past_date = date(2024, 1, 10)

    async with app.run_test():
        # Set to a past date
        app.selected_date = past_date
        app.load_entries()  # Sync the WeekBar's selected_date

        # Navigate backward (should work)
        app.action_navigate_left()
        assert app.selected_date == date(2024, 1, 9)

        # Navigate forward (should work, won't hit today yet)
        app.action_navigate_right()
        assert app.selected_date == past_date


@pytest.mark.asyncio
async def test_navigate_to_today_blocks_forward(db_path: Path) -> None:
    """Test that navigating all the way to today blocks further forward.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    today = date.today()
    past_date = today - timedelta(days=2)

    async with app.run_test():
        # Start on past date
        app.selected_date = past_date

        # Navigate to today (2 steps)
        app.action_navigate_right()
        app.action_navigate_right()
        assert app.selected_date == today

        # Try to go beyond today (should be blocked)
        app.action_navigate_right()
        assert app.selected_date == today


@pytest.mark.asyncio
async def test_jump_to_today_from_past_date(db_path: Path) -> None:
    """Test that jump_to_today from a past date works correctly.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)
    today = date.today()

    async with app.run_test():
        # Navigate to past
        app.selected_date = date(2024, 1, 1)
        assert app.selected_date != today

        # Jump to today
        app.action_jump_to_today()
        assert app.selected_date == today

        # Try to navigate forward (should be blocked)
        app.action_navigate_right()
        assert app.selected_date == today
