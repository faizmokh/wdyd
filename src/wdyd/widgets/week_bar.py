"""Date navigation bar widget for wdyd application.

Displays a single selected date with entry indicator and navigation arrows.
"""

from collections.abc import Callable
from datetime import date, timedelta

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Static


class WeekBar(Widget):
    """Date navigation bar showing a single selected date.

    Displays the selected date with:
    - Date in "Day Mon DD" format (e.g., "Mon Feb 3")
    - Entry indicator (● for days with entries, ○ for empty days)
    - Bold cyan highlighting when selected date is today
    - Navigation arrows (◀ always shown, ▶ hidden when on max_date)

    Attributes:
        selected_date: Currently selected date (reactive).
        has_entries: Callback to check if a date has entries.
        max_date: Maximum date for navigation (typically today).
    """

    selected_date: reactive[date] = reactive(date.today)

    def __init__(
        self,
        selected_date: date | None = None,
        has_entries: Callable[[date], bool] | None = None,
        max_date: date | None = None,
    ) -> None:
        """Initialize WeekBar widget.

        Args:
            selected_date: Initial selected date (defaults to today).
            has_entries: Optional callback that takes a date and returns bool
                        indicating if that date has any entries.
            max_date: Optional maximum date for navigation. If set, prevents
                      navigating to dates beyond this value.
        """
        super().__init__()
        self.selected_date = selected_date or date.today()
        self.has_entries: Callable[[date], bool] = has_entries or (lambda _: False)
        self.max_date = max_date

    def compose(self) -> ComposeResult:
        """Compose the week bar widget.

        Yields:
            Static widget containing the week bar display.
        """
        yield Static(id="week-display")

    def watch_selected_date(self, _new_date: date) -> None:
        """React to selected date changes by updating the display.

        Args:
            _new_date: The newly selected date (unused, handled by framework).
        """
        if self.is_mounted:
            self.update_display()

    def update_display(self) -> None:
        """Update the week bar display based on current selected date."""
        display = self.query_one("#week-display", Static)

        # Format the selected date as "Day Mon DD"
        day_name = self.selected_date.strftime("%a")
        month_name = self.selected_date.strftime("%b")
        day_num = self.selected_date.day

        # Check for entries
        has_entry = self.has_entries(self.selected_date)
        indicator = "●" if has_entry else "○"

        # Check if selected date is today for special styling
        today = date.today()
        date_str = f"{day_name} {month_name} {day_num}"

        if self.selected_date == today:
            # Today gets bold cyan when selected
            formatted_date = f"[bold cyan]{date_str}[/bold cyan]"
        else:
            formatted_date = date_str

        # Check if at max_date to hide right arrow
        on_max_date = self.max_date is not None and self.selected_date >= self.max_date

        # Build display with left arrow, date, entry indicator, and optional right arrow
        if on_max_date:
            display.update(f"◀ {formatted_date} {indicator}")
        else:
            display.update(f"◀ {formatted_date} {indicator} ▶")

    def navigate_day(self, delta: int) -> None:
        """Navigate to a different day.

        Args:
            delta: Number of days to move (-1 for previous, +1 for next).
        """
        new_date = self.selected_date + timedelta(days=delta)

        # Check if navigation would exceed max_date
        if self.max_date is not None and new_date > self.max_date:
            return  # Silently ignore navigation beyond max_date

        self.selected_date = new_date

    def navigate_to_today(self) -> None:
        """Navigate to today's date."""
        self.selected_date = date.today()

    def on_mount(self) -> None:
        """Initialize display when widget is mounted."""
        self.update_display()
