"""Main Textual application for wdyd standup tracker.

Orchestrates the UI and handles user interactions for daily standup tracking.
"""

import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Footer, Header

from wdyd.db import Database
from wdyd.models import Entry
from wdyd.widgets.command_input import CommandInput
from wdyd.widgets.entry_list import EntryList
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

    WeekBar {
        height: 3;
        padding: 1;
        background: $panel;
    }

    .section-container {
        height: 1fr;
        padding: 1;
    }

    .section-header {
        text-style: bold;
        margin-bottom: 1;
    }

    EntryList {
        height: 1fr;
        border: solid $primary;
    }

    CommandInput {
        height: 3;
        padding: 1;
        background: $panel;
    }
    """

    BINDINGS: ClassVar = [
        ("up", "navigate_up", "Navigate up"),
        ("down", "navigate_down", "Navigate down"),
        ("left", "navigate_left", "Previous day"),
        ("right", "navigate_right", "Next day"),
        ("tab", "switch_section", "Switch section"),
        ("x", "toggle_done", "Toggle done"),
        ("d", "delete_entry", "Delete entry"),
        ("t", "jump_to_today", "Jump to today"),
        ("?", "help", "Show help"),
        ("ctrl+c", "quit", "Quit"),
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
        yield WeekBar(
            selected_date=self.selected_date,
            has_entries=self.has_entries,
        )

        with Container(classes="section-container"):
            yield Vertical(
                classes="plan-section",
            )
            yield EntryList(
                section="plan",
                current_date=self.selected_date,
                on_entry_action=self.handle_entry_action,
            )

        with Container(classes="section-container"):
            yield Vertical(
                classes="blocker-section",
            )
            yield EntryList(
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

    def has_entries(self, check_date: date) -> bool:
        """Check if a given date has any entries.

        Args:
            check_date: Date to check for entries.

        Returns:
            True if the date has any plan or blocker entries.
        """
        entries = self.db.get_entries_by_date(check_date.isoformat())
        return len(entries) > 0

    def load_entries(self) -> None:
        """Load entries for the currently selected date."""
        date_str = self.selected_date.isoformat()

        # Load plan entries
        plan_rows = self.db.get_entries_by_date(date_str, "plan")
        plan_entries = [self.row_to_entry(row) for row in plan_rows]
        plan_list = self.query_one("EntryList[section='plan']", EntryList)
        plan_list.set_entries(plan_entries)

        # Load blocker entries
        blocker_rows = self.db.get_entries_by_date(date_str, "blocker")
        blocker_entries = [self.row_to_entry(row) for row in blocker_rows]
        blocker_list = self.query_one("EntryList[section='blocker']", EntryList)
        blocker_list.set_entries(blocker_entries)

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
            action: Action type ('toggle', 'delete', 'edit').
            entry_id: ID of the entry to act on.
        """
        if action == "toggle":
            self.db.toggle_done(entry_id)
            self.load_entries()
        elif action == "delete":
            self.db.delete_entry(entry_id)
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
            return self.query_one(
                f"EntryList[section='{self.focused_section}']",
                EntryList,
            )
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
        self.selected_date -= timedelta(days=1)
        self.load_entries()

    def action_navigate_right(self) -> None:
        """Navigate to the next day."""
        self.selected_date += timedelta(days=1)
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

    def action_jump_to_today(self) -> None:
        """Jump to today's date."""
        self.selected_date = date.today()
        self.load_entries()

    def action_help(self) -> None:
        """Show help overlay."""
        # TODO: Implement help overlay

    async def action_quit(self) -> None:
        """Quit the application."""
        self.exit()

    def on_shutdown(self) -> None:
        """Clean up resources when app shuts down."""
        self.db.close()
