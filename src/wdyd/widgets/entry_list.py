"""Entry list widget for displaying plan and blocker items.

Shows a numbered list of entries with done status and selection support.
"""

from collections.abc import Callable
from datetime import date

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label

from wdyd.models import Entry


class EntryItem(Widget):
    """A single entry item in the list.

    Displays entry number, done status, and text with optional highlighting.

    Attributes:
        entry: The Entry model containing the item data.
        item_number: Display number for the item (1-based).
        is_selected: Whether this item is currently selected.
    """

    is_selected: reactive[bool] = reactive(False)

    def __init__(
        self,
        entry: Entry,
        item_number: int,
        is_selected: bool = False,
    ) -> None:
        """Initialize entry item widget.

        Args:
            entry: The Entry model containing the item data.
            item_number: Display number for the item (1-based).
            is_selected: Whether this item is currently selected.
        """
        super().__init__()
        self.entry = entry
        self.item_number = item_number
        self.is_selected = is_selected

    def compose(self) -> ComposeResult:
        """Compose the entry item widget.

        Yields:
            Label widget containing the formatted entry.
        """
        # Format the entry text immediately
        done_marker = "✓" if self.entry.done else " "
        text = f"{self.item_number}. {done_marker} {self.entry.text}"

        # Apply selection highlighting if needed
        if self.is_selected:
            text = f"[reverse]{text}[/reverse]"

        yield Label(text, id=f"entry-{self.entry.id}")

    def watch_is_selected(self, _selected: bool) -> None:
        """React to selection state changes by updating display.

        Args:
            _selected: New selection state (unused, handled by framework).
        """
        if self.is_mounted:
            self.update_display()

    def update_display(self) -> None:
        """Update the entry item display based on current state."""
        if not self.is_mounted:
            return

        try:
            label = self.query_one(Label)
        except Exception:
            # Widget not yet composed
            return

        # Format the entry text
        done_marker = "✓" if self.entry.done else " "
        text = f"{self.item_number}. {done_marker} {self.entry.text}"

        # Apply selection highlighting
        if self.is_selected:
            text = f"[reverse]{text}[/reverse]"

        label.update(text)

    def on_mount(self) -> None:
        """Initialize display when widget is mounted."""
        self.update_display()


class EntryList(Widget):
    """List widget for displaying plan or blocker entries.

    Displays a scrollable list of entries with selection support and
    keyboard navigation.

    Attributes:
        section: Section type ('plan' or 'blocker').
        current_date: Date for which entries are displayed.
        selected_index: Index of currently selected entry (0-based).
        entries: List of Entry models to display.
        on_entry_action: Callback for entry actions (edit, delete, toggle).
    """

    selected_index: reactive[int] = reactive(0)
    entries: reactive[list[Entry]] = reactive(list, always_update=True)

    def __init__(
        self,
        section: str,
        current_date: date | None = None,
        on_entry_action: Callable[[str, int], None] | None = None,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize entry list widget.

        Args:
            section: Section type ('plan' or 'blocker').
            current_date: Date for which entries are displayed.
            on_entry_action: Optional callback for entry actions.
                           Called with (action_type, entry_id).
            name: Optional widget name.
            id: Optional widget ID.
        """
        super().__init__(name=name, id=id)
        self.section = section
        self.current_date = current_date or date.today()
        self.on_entry_action = on_entry_action or (lambda _action, _id: None)
        self.entries = []

    def compose(self) -> ComposeResult:
        """Compose the entry list widget.

        Yields:
            VerticalScroll container for the entry items.
        """
        yield VerticalScroll(id=f"{self.section}-scroll")

    def watch_entries(self, _new_entries: list[Entry]) -> None:
        """React to entries list changes by refreshing the display.

        Args:
            _new_entries: New list of entries (unused, handled by framework).
        """
        if self.is_mounted:
            self.refresh_list()

    def watch_selected_index(self, _new_index: int) -> None:
        """React to selection index changes by updating item highlights.

        Args:
            _new_index: New selection index (unused, handled by framework).
        """
        if self.is_mounted:
            self.refresh_list()

    def refresh_list(self) -> None:
        """Refresh the entire entry list display."""
        try:
            container = self.query_one(f"#{self.section}-scroll", VerticalScroll)
        except Exception:
            # Container not found - widget might not be fully mounted yet
            return

        container.remove_children()

        if not self.entries:
            # Show empty state hint
            section = self.section.capitalize()
            command = section.lower()
            hint_text = f"No {command}s yet.\nType /{command} <text> to add an item."
            container.mount(Label(hint_text, classes="empty-hint"))
            return

        for i, entry in enumerate(self.entries):
            item = EntryItem(
                entry=entry,
                item_number=i + 1,
                is_selected=(i == self.selected_index),
            )
            container.mount(item)

    def set_entries(self, entries: list[Entry]) -> None:
        """Set the list of entries to display.

        Args:
            entries: List of Entry models to display.
        """
        self.entries = entries
        # Reset selection to first item if list is not empty
        if entries:
            self.selected_index = min(self.selected_index, len(entries) - 1)
        else:
            self.selected_index = 0

    def navigate_up(self) -> None:
        """Move selection to previous item."""
        if self.entries and self.selected_index > 0:
            self.selected_index -= 1

    def navigate_down(self) -> None:
        """Move selection to next item."""
        if self.entries and self.selected_index < len(self.entries) - 1:
            self.selected_index += 1

    def get_selected_entry(self) -> Entry | None:
        """Get the currently selected entry.

        Returns:
            The selected Entry model, or None if no entries exist.
        """
        if self.entries and 0 <= self.selected_index < len(self.entries):
            return self.entries[self.selected_index]
        return None

    def delete_selected(self) -> None:
        """Delete the currently selected entry."""
        selected = self.get_selected_entry()
        if selected:
            self.on_entry_action("delete", selected.id)

    def toggle_selected(self) -> None:
        """Toggle done status of the currently selected entry."""
        selected = self.get_selected_entry()
        if selected:
            self.on_entry_action("toggle", selected.id)

    def edit_selected(self) -> None:
        """Trigger edit mode for the currently selected entry."""
        selected = self.get_selected_entry()
        if selected:
            self.on_entry_action("edit", selected.id)

    def move_selected(self) -> None:
        """Move the currently selected entry to another section."""
        selected = self.get_selected_entry()
        if selected:
            self.on_entry_action("move", selected.id)
