"""Integration tests for initial focus state of WdydApp.

Tests that the command input receives focus when the app starts and
after the help screen is dismissed.
"""

from pathlib import Path

import pytest
from textual.widgets import Input

from wdyd.app import WdydApp
from wdyd.widgets.command_input import CommandInput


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
async def test_command_input_has_initial_focus(db_path: Path) -> None:
    """Test that the command input receives focus when the app starts.

    This ensures users can immediately start typing commands without
    manually focusing the input widget.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test() as pilot:
        # User dismisses the help screen with Escape
        await pilot.press("escape")
        await pilot.pause()

        # The command input widget should be focused
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        # Verify the input widget is focused
        assert input_widget.has_focus, (
            "Command input should have focus after app starts "
            "and help screen is dismissed"
        )


@pytest.mark.asyncio
async def test_command_input_receives_keys_after_help_dismissed_by_escape(
    db_path: Path,
) -> None:
    """Test that command input receives keyboard input after help dismissed with Escape.

    This tests the actual user flow: app starts, help screen shows,
    user presses Escape to dismiss it, then starts typing commands.

    Args:
        db_path: Path to temporary database file.
    """
    app = WdydApp(db_path)

    async with app.run_test() as pilot:
        # Help screen is showing initially
        # User presses Escape to dismiss help screen
        await pilot.press("escape")
        await pilot.pause()

        # User types a command
        await pilot.press("slash", "p", "l", "a", "n", " ", "t", "e", "s", "t")
        await pilot.pause()

        # Command input should have received the keys
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)
        assert input_widget.value == "/plan test", (
            "Command input should receive keyboard input after help screen "
            "is dismissed with Escape key"
        )
