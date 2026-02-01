"""Command input widget for wdyd command palette.

Provides a command-line style input for quick entry creation and commands.
"""

from collections.abc import Callable

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Input


class CommandInput(Widget):
    """Command palette input widget.

    Accepts commands like:
    - /plan <text> - Add item to Plan
    - /blocker <text> - Add item to Blockers
    - /rm <n> - Delete item #n
    - /clear plan|blockers - Clear section
    - /quit or /q - Exit app

    Attributes:
        is_enabled: Whether the input is enabled (only for today).
        on_command: Callback for when a valid command is submitted.
    """

    is_enabled: reactive[bool] = reactive(True)

    def __init__(
        self,
        is_enabled: bool = True,
        on_command: Callable[[str, str], None] | None = None,
    ) -> None:
        """Initialize command input widget.

        Args:
            is_enabled: Whether the input is enabled.
            on_command: Optional callback for command submission.
                       Called with (command_type, command_args).
        """
        super().__init__()
        self.is_enabled = is_enabled
        self.on_command = on_command or (lambda _cmd, _args: None)

    def compose(self) -> ComposeResult:
        """Compose the command input widget.

        Yields:
            Input widget for command entry.
        """
        yield Input(
            placeholder="Enter command (e.g., /plan Fix bug)",
            id="command-input",
        )

    def watch_is_enabled(self, enabled: bool) -> None:
        """React to enabled state changes.

        Args:
            enabled: New enabled state.
        """
        # Only update if widget is mounted and has children
        if not self.is_mounted:
            return

        try:
            input_widget = self.query_one(Input)
        except Exception:
            # Widget not yet composed
            return

        input_widget.disabled = not enabled
        if not enabled:
            input_widget.placeholder = "Commands disabled (viewing past day)"
        else:
            input_widget.placeholder = "Enter command (e.g., /plan Fix bug)"

    def on_mount(self) -> None:
        """Initialize widget state when mounted."""
        input_widget = self.query_one(Input)
        input_widget.disabled = not self.is_enabled
        if not self.is_enabled:
            input_widget.placeholder = "Commands disabled (viewing past day)"
        else:
            input_widget.placeholder = "Enter command (e.g., /plan Fix bug)"

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle command submission.

        Args:
            event: The input submission event.
        """
        command_text = event.value.strip()

        # Ignore empty commands
        if not command_text:
            return

        # Parse and validate command
        if not command_text.startswith("/"):
            await self.show_error("Commands must start with /")
            return

        # Split command and args
        parts = command_text[1:].split(maxsplit=1)
        if not parts:
            await self.show_error("Invalid command")
            return

        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        # Validate known commands
        valid_commands = {"plan", "blocker", "rm", "clear", "quit", "q"}
        if cmd not in valid_commands:
            await self.show_error(f"Unknown command: /{cmd}")
            return

        # Execute the command
        self.on_command(cmd, args)

        # Clear the input after successful command
        input_widget = self.query_one(Input)
        input_widget.value = ""

    async def show_error(self, message: str) -> None:
        """Display an error message to the user.

        Args:
            message: Error message to display.
        """
        # For now, just update the placeholder with the error
        # In a full implementation, this could show a toast notification
        input_widget = self.query_one(Input)
        original_placeholder = input_widget.placeholder
        input_widget.placeholder = f"Error: {message}"

        # Reset placeholder after a delay (placeholder for future improvement)
        # TODO: Implement proper error notification system
        input_widget.placeholder = original_placeholder

    def focus_input(self) -> None:
        """Set focus to the command input field."""
        input_widget = self.query_one(Input)
        input_widget.focus()
