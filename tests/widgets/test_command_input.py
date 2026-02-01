"""Tests for CommandInput widget."""

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Input

from wdyd.widgets.command_input import CommandInput


class CommandInputTestApp(App[None]):
    """Test app for CommandInput widget."""

    def __init__(self, is_enabled: bool = True) -> None:
        """Initialize test app."""
        super().__init__()
        self.is_enabled = is_enabled
        self.last_command: tuple[str, str] | None = None

    def compose(self) -> ComposeResult:
        """Compose test app with CommandInput."""
        yield CommandInput(
            is_enabled=self.is_enabled,
            on_command=self.handle_command,
        )

    def handle_command(self, cmd: str, args: str) -> None:
        """Record command for testing."""
        self.last_command = (cmd, args)


@pytest.mark.asyncio
async def test_command_input_initialization():
    """Test CommandInput initializes correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        assert command_input.is_enabled is True

        input_widget = command_input.query_one(Input)
        assert input_widget.disabled is False


@pytest.mark.asyncio
async def test_command_input_disabled_state():
    """Test CommandInput can be disabled."""
    app = CommandInputTestApp(is_enabled=False)
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        assert command_input.is_enabled is False

        input_widget = command_input.query_one(Input)
        assert input_widget.disabled is True
        assert "disabled" in input_widget.placeholder.lower()


@pytest.mark.asyncio
async def test_command_input_plan_command():
    """Test /plan command is parsed correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        # Submit a /plan command
        input_widget.value = "/plan Fix the authentication bug"
        await input_widget.action_submit()

        # Wait for processing
        await _pilot.pause()

        assert app.last_command == ("plan", "Fix the authentication bug")
        assert input_widget.value == ""  # Should clear after submission


@pytest.mark.asyncio
async def test_command_input_blocker_command():
    """Test /blocker command is parsed correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/blocker Waiting on API access"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("blocker", "Waiting on API access")


@pytest.mark.asyncio
async def test_command_input_rm_command():
    """Test /rm command is parsed correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/rm 3"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("rm", "3")


@pytest.mark.asyncio
async def test_command_input_clear_command():
    """Test /clear command is parsed correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/clear plan"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("clear", "plan")


@pytest.mark.asyncio
async def test_command_input_quit_command():
    """Test /quit command is parsed correctly."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/quit"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("quit", "")


@pytest.mark.asyncio
async def test_command_input_q_shortcut():
    """Test /q shortcut for quit."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/q"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("q", "")


@pytest.mark.asyncio
async def test_command_input_case_insensitive():
    """Test commands are case-insensitive."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/PLAN Test case"
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command == ("plan", "Test case")


@pytest.mark.asyncio
async def test_command_input_empty_command():
    """Test empty input is ignored."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = ""
        await input_widget.action_submit()
        await _pilot.pause()

        assert app.last_command is None


@pytest.mark.asyncio
async def test_command_input_invalid_command():
    """Test invalid command shows error."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "/invalid"
        await input_widget.action_submit()
        await _pilot.pause()

        # Command should not be processed
        assert app.last_command is None


@pytest.mark.asyncio
async def test_command_input_missing_slash():
    """Test command without slash shows error."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        input_widget = command_input.query_one(Input)

        input_widget.value = "plan without slash"
        await input_widget.action_submit()
        await _pilot.pause()

        # Command should not be processed
        assert app.last_command is None


@pytest.mark.asyncio
async def test_command_input_focus():
    """Test focus_input method works."""
    app = CommandInputTestApp()
    async with app.run_test() as _pilot:
        command_input = app.query_one(CommandInput)
        command_input.focus_input()

        # Input should have focus
        input_widget = command_input.query_one(Input)
        assert input_widget.has_focus
