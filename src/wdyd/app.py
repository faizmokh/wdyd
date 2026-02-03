"""Main Textual application for wdyd standup tracker.

Orchestrates the UI and handles user interactions for daily standup tracking.
"""

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container, Vertical
from textual.events import ScreenResume
from textual.widgets import Footer, Header

from wdyd.db import Database
from wdyd.models import Entry
from wdyd.widgets.command_input import CommandInput
from wdyd.widgets.entry_list import EntryList
from wdyd.widgets.help_screen import HelpScreen
from wdyd.widgets.section_header import SectionHeader
from wdyd.widgets.week_bar import WeekBar


class WdydApp(App[None]):
    """Main Textual application for wdyd standup tracker.

    Provides a TUI interface for tracking daily plans and blockers with
    week navigation and command palette.

    Attributes:
        db: Database handler for SQLite operations.
        selected_date: Currently selected date for viewing/editing.
        focused_section: Which section is currently focused ('plan' or 'blocker').
    """

    CSS = """
    Screen {
        background: $surface;
    }

    Header {
        dock: top;
    }

    Footer {
        dock: bottom;
    }

    #main-content {
        width: 100%;
    }

    WeekBar {
        height: 3;
        padding: 1;
        background: $panel;
    }

    .section-container {
        height: 1fr;
        padding: 1;
    }

    SectionHeader {
        text-style: bold;
        margin-bottom: 1;
        color: $accent;
    }

    EntryList {
        height: 1fr;
        border: solid $primary;
    }

    EntryItem {
        height: auto;
        width: 100%;
    }

    EntryItem Label {
        height: auto;
        width: 100%;
    }

    .empty-hint {
        text-style: italic;
        color: $text-muted;
        padding: 1;
    }

    CommandInput {
        height: 3;
        background: $panel;
        padding: 0 1;
    }

    CommandInput Input {
        height: auto;
    }
    """

    BINDINGS: ClassVar = [
        Binding("up", "navigate_up", "Navigate up", show=False),
        Binding("down", "navigate_down", "Navigate down", show=False),
        Binding("left", "navigate_left", "Prev day", priority=True),
        Binding("right", "navigate_right", "Next day", priority=True),
        Binding("tab", "switch_section", "Switch section", show=False),
        Binding("x", "toggle_done", "Toggle done", priority=True),
        Binding("d", "delete_entry", "Delete", priority=True),
        Binding("m", "move_entry", "Move entry", priority=True),
        Binding("t", "jump_to_today", "Today", priority=True),
        Binding("?", "help", "Help", priority=True),
        Binding("ctrl+c", "quit", "Quit", show=False),
    ]

    def __init__(self, db_path: Path) -> None:
        """Initialize the wdyd application.

        Args:
            db_path: Path to the SQLite database file.
        """
        super().__init__()
        self.db = Database(db_path)
        self.selected_date = date.today()
        self.focused_section = "plan"

    def compose(self) -> ComposeResult:
        """Compose the application UI.

        Yields:
            UI components including header, week bar, entry lists, and command input.
        """
        yield Header()

        with Vertical(id="main-content"):
            yield WeekBar(
                selected_date=self.selected_date,
                has_entries=self.has_entries,
                max_date=date.today(),  # Prevent navigation to future dates
            )

            with Container(classes="section-container"):
                yield SectionHeader(section="plan", id="plan-header")
                yield EntryList(
                    id="plan-list",
                    section="plan",
                    current_date=self.selected_date,
                    on_entry_action=self.handle_entry_action,
                )

            with Container(classes="section-container"):
                yield SectionHeader(section="blocker", id="blocker-header")
                yield EntryList(
                    id="blocker-list",
                    section="blocker",
                    current_date=self.selected_date,
                    on_entry_action=self.handle_entry_action,
                )

            yield CommandInput(
                is_enabled=(self.selected_date == date.today()),
                on_command=self.handle_command,
            )

        yield Footer()

    def on_mount(self) -> None:
        """Initialize app state when mounted."""
        self.db.initialize()
        self.load_entries()
        # Show help on first launch (modal screen, will block input until dismissed)
        # Use callback to restore focus when help screen is dismissed
        self.push_screen(HelpScreen(), self._restore_command_input_focus)

    def has_entries(self, check_date: date) -> bool:
        """Check if a given date has any entries.

        Args:
            check_date: Date to check for entries.

        Returns:
            True if the date has any plan or blocker entries.
        """
        if not self.db.conn:
            # Database not initialized yet (happens during compose)
            return False
        entries = self.db.get_entries_by_date(check_date.isoformat())
        return len(entries) > 0

    def load_entries(self) -> None:
        """Load entries for the currently selected date."""
        date_str = self.selected_date.isoformat()

        # Load plan entries
        plan_rows = self.db.get_entries_by_date(date_str, "plan")
        plan_entries = [self.row_to_entry(row) for row in plan_rows]
        plan_list = self.query_one("#plan-list", EntryList)
        plan_list.set_entries(plan_entries)

        # Load blocker entries
        blocker_rows = self.db.get_entries_by_date(date_str, "blocker")
        blocker_entries = [self.row_to_entry(row) for row in blocker_rows]
        blocker_list = self.query_one("#blocker-list", EntryList)
        blocker_list.set_entries(blocker_entries)

        # Update section header counts
        plan_header = self.query_one("#plan-header", SectionHeader)
        plan_header.update_count(len(plan_entries))
        blocker_header = self.query_one("#blocker-header", SectionHeader)
        blocker_header.update_count(len(blocker_entries))

        # Update week bar
        week_bar = self.query_one(WeekBar)
        week_bar.selected_date = self.selected_date

        # Update command input enabled state
        command_input = self.query_one(CommandInput)
        command_input.is_enabled = self.selected_date == date.today()

    @staticmethod
    def row_to_entry(row: object) -> Entry:
        """Convert database row to Entry model.

        Args:
            row: Database row (sqlite3.Row object).

        Returns:
            Entry model instance.
        """
        if not isinstance(row, sqlite3.Row):
            raise TypeError("Expected sqlite3.Row object")

        return Entry(
            id=row["id"],
            date=row["date"],
            section=row["section"],
            text=row["text"],
            done=bool(row["done"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def handle_command(self, cmd: str, args: str) -> None:
        """Handle command from command input.

        Args:
            cmd: Command type (e.g., 'plan', 'blocker', 'rm').
            args: Command arguments.
        """
        if cmd in ("quit", "q"):
            self.exit()
        elif cmd == "plan":
            self.add_entry("plan", args)
        elif cmd == "blocker":
            self.add_entry("blocker", args)
        elif cmd == "rm":
            self.delete_entry_by_number(args)
        elif cmd == "clear":
            self.clear_section(args)

    def handle_entry_action(self, action: str, entry_id: int) -> None:
        """Handle action on an entry.

        Args:
            action: Action type ('toggle', 'delete', 'edit', 'move').
            entry_id: ID of the entry to act on.
        """
        if action == "toggle":
            self.db.toggle_done(entry_id)
            self.load_entries()
        elif action == "delete":
            self.db.delete_entry(entry_id)
            self.load_entries()
        elif action == "move":
            # Determine destination section (opposite of current)
            dest = "blocker" if self.focused_section == "plan" else "plan"
            self.db.move_entry(entry_id, dest)
            # Switch focus to follow the entry
            self.focused_section = dest
            self.load_entries()
        elif action == "edit":
            # TODO: Implement inline editing
            pass

    def add_entry(self, section: str, text: str) -> None:
        """Add a new entry to the database.

        Args:
            section: Section type ('plan' or 'blocker').
            text: Entry text content.
        """
        if not text.strip():
            return

        self.db.add_entry(
            date=self.selected_date.isoformat(),
            section=section,
            text=text.strip(),
        )
        self.load_entries()

        # Focus the command input again
        command_input = self.query_one(CommandInput)
        command_input.focus_input()

    def delete_entry_by_number(self, num_str: str) -> None:
        """Delete entry by its display number.

        Args:
            num_str: String representation of the entry number.
        """
        try:
            num = int(num_str)
        except ValueError:
            return

        # Get the currently focused section's entry list
        entry_list = self.get_focused_list()
        if entry_list and entry_list.entries and 1 <= num <= len(entry_list.entries):
            entry = entry_list.entries[num - 1]
            self.db.delete_entry(entry.id)
            self.load_entries()

    def clear_section(self, section: str) -> None:
        """Clear all entries in a section.

        Args:
            section: Section to clear ('plan' or 'blocker').
        """
        if section in ("plan", "blocker"):
            self.db.clear_section(
                date=self.selected_date.isoformat(),
                section=section,
            )
            self.load_entries()

    def get_focused_list(self) -> EntryList | None:
        """Get the currently focused entry list.

        Returns:
            The focused EntryList widget, or None if not found.
        """
        try:
            list_id = f"#{self.focused_section}-list"
            return self.query_one(list_id, EntryList)
        except Exception:
            return None

    def action_navigate_up(self) -> None:
        """Navigate to the previous item in the current list."""
        entry_list = self.get_focused_list()
        if entry_list:
            entry_list.navigate_up()

    def action_navigate_down(self) -> None:
        """Navigate to the next item in the current list."""
        entry_list = self.get_focused_list()
        if entry_list:
            entry_list.navigate_down()

    def action_navigate_left(self) -> None:
        """Navigate to the previous day."""
        week_bar = self.query_one(WeekBar)
        week_bar.navigate_day(-1)
        self.selected_date = week_bar.selected_date
        self.load_entries()

    def action_navigate_right(self) -> None:
        """Navigate to the next day."""
        week_bar = self.query_one(WeekBar)
        week_bar.navigate_day(1)
        self.selected_date = week_bar.selected_date
        self.load_entries()

    def action_switch_section(self) -> None:
        """Switch focus between plan and blocker sections."""
        self.focused_section = "blocker" if self.focused_section == "plan" else "plan"

    def action_toggle_done(self) -> None:
        """Toggle done status of the currently selected entry."""
        entry_list = self.get_focused_list()
        if entry_list:
            entry_list.toggle_selected()

    def action_delete_entry(self) -> None:
        """Delete the currently selected entry."""
        entry_list = self.get_focused_list()
        if entry_list:
            entry_list.delete_selected()

    def action_move_entry(self) -> None:
        """Move selected entry to the other section."""
        # Only allow moves on today's date
        if self.selected_date != date.today():
            return

        entry_list = self.get_focused_list()
        if entry_list:
            entry_list.move_selected()

    def action_jump_to_today(self) -> None:
        """Jump to today's date."""
        self.selected_date = date.today()
        self.load_entries()

    def action_help(self) -> None:
        """Show help overlay."""
        self.push_screen(HelpScreen(), self._restore_command_input_focus)

    async def action_quit(self) -> None:
        """Quit the application."""
        self.exit()

    def _restore_command_input_focus(self, _result: None = None) -> None:
        """Restore focus to command input after modal screen dismissal.

        Args:
            _result: Unused result from the dismissed screen.
        """
        command_input = self.query_one(CommandInput)
        command_input.focus_input()

    def on_screen_resume(self, _event: ScreenResume) -> None:
        """Restore focus to command input when main screen resumes.

        This handles cases where modal screens are dismissed via pop_screen()
        instead of dismiss().

        Args:
            _event: The screen resume event (unused).
        """
        self._restore_command_input_focus()

    def on_shutdown(self) -> None:
        """Clean up resources when app shuts down."""
        self.db.close()
