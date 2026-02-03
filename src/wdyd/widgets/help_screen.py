"""Help screen overlay for displaying keyboard shortcuts and commands."""

from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.events import Key
from textual.screen import ModalScreen
from textual.widgets import Button, Static


class HelpScreen(ModalScreen[None]):
    """Help screen showing keyboard shortcuts and commands.

    Displays a modal overlay with all available keyboard shortcuts
    and command-line options.
    """

    CSS = """
    HelpScreen {
        align: center middle;
    }

    .help-container {
        width: 70%;
        height: 70%;
        background: $surface;
        border: thick $primary;
        padding: 2;
    }

    .help-title {
        text-align: center;
        text-style: bold;
        text-style: italic;
        margin-bottom: 2;
        color: $accent;
    }

    .help-section {
        margin-bottom: 2;
    }

    .help-section-title {
        text-style: bold;
        margin-bottom: 1;
        color: $success;
    }

    .help-row {
        height: auto;
    }

    .help-key {
        width: 25;
        text-style: bold;
        color: $warning;
    }

    .help-desc {
        width: 1fr;
    }

    .close-button {
        margin-top: 2;
    }
    """

    def compose(self) -> ComposeResult:  # noqa: PLR0915
        """Compose the help screen UI."""
        with Vertical(classes="help-container"):
            yield Static("Keyboard Shortcuts & Commands", classes="help-title")

            with Vertical(classes="help-section"):
                yield Static("Navigation:", classes="help-section-title")
                with Horizontal(classes="help-row"):
                    yield Static("← / →", classes="help-key")
                    yield Static("Previous / Next day", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("↑ / ↓", classes="help-key")
                    yield Static("Navigate up / down in list", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("Tab", classes="help-key")
                    yield Static("Switch between Plan & Blockers", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("t", classes="help-key")
                    yield Static("Jump to today", classes="help-desc")

            with Vertical(classes="help-section"):
                yield Static("Entry Actions:", classes="help-section-title")
                with Horizontal(classes="help-row"):
                    yield Static("x", classes="help-key")
                    yield Static("Toggle done status", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("d", classes="help-key")
                    yield Static("Delete selected entry", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("m", classes="help-key")
                    yield Static(
                        "Move to other section (plan ↔ blocker)", classes="help-desc"
                    )

            with Vertical(classes="help-section"):
                yield Static("Command Input (at bottom):", classes="help-section-title")
                with Horizontal(classes="help-row"):
                    yield Static("/plan <text>", classes="help-key")
                    yield Static("Add plan item", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("/blocker <text>", classes="help-key")
                    yield Static("Add blocker item", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("/rm <n>", classes="help-key")
                    yield Static("Delete item #n", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("/clear <section>", classes="help-key")
                    yield Static("Clear plan/blocker section", classes="help-desc")

            with Vertical(classes="help-section"):
                yield Static("Other:", classes="help-section-title")
                with Horizontal(classes="help-row"):
                    yield Static("?", classes="help-key")
                    yield Static("Show this help screen", classes="help-desc")
                with Horizontal(classes="help-row"):
                    yield Static("Ctrl+C", classes="help-key")
                    yield Static("Quit application", classes="help-desc")

            with Center():
                yield Button("Close", variant="primary", classes="close-button")

    def on_key(self, event: Key) -> None:
        """Handle key presses - dismiss on Escape.

        Args:
            event: The key event.
        """
        if event.key == "escape":
            self.dismiss()

    def on_button_pressed(self) -> None:
        """Close the help screen when button is pressed."""
        self.dismiss()
