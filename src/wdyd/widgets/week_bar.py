"""Week navigation bar widget for wdyd application.

Displays a horizontal week strip with day indicators and navigation.
"""

from collections.abc import Callable
from datetime import date, timedelta

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Static


class WeekBar(Widget):
    """Week navigation bar showing Mon-Sun with indicators.

    Displays the current week with:
    - Day names (Mon, Tue, etc.)
    - Entry indicators (● for days with entries, ○ for empty days)
    - Highlighted selected day
    - Navigation arrows (◀ ▶)

    Attributes:
        selected_date: Currently selected date (reactive).
        has_entries: Callback to check if a date has entries.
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

        # Get the start of the week (Monday)
        current_date = self.selected_date
        days_since_monday = current_date.weekday()
        week_start = current_date - timedelta(days=days_since_monday)

        # Get today for special highlighting
        today = date.today()
        on_max_date = self.max_date is not None and current_date >= self.max_date

        # Build the week display
        parts = ["◀"]  # Left arrow always shown

        for i in range(7):
            day_date = week_start + timedelta(days=i)
            day_name = day_date.strftime("%a")

            # Add spacing
            parts.append(" ")

            # Apply different styles based on date context
            if day_date == current_date:
                # Currently selected day - bold cyan
                parts.append(f"[bold cyan]{day_name}[/bold cyan]")
            elif day_date == today:
                # Today (if not selected) - cyan but not bold
                parts.append(f"[cyan]{day_name}[/cyan]")
            else:
                # Regular day
                parts.append(day_name)

        # Only show right arrow if not at max_date
        if not on_max_date:
            parts.append(" ▶")

        # Add indicator row
        parts.append("\n ")
        for i in range(7):
            day_date = week_start + timedelta(days=i)
            has_entry = self.has_entries(day_date)

            # Different indicator styles for today
            if day_date == today:
                # Today's indicator is more prominent
                indicator = "[cyan]●[/cyan]" if has_entry else "[cyan]○[/cyan]"
            else:
                indicator = "●" if has_entry else "○"

            # Calculate spacing (roughly centered under day name)
            if i == 0:
                parts.append(f" {indicator}  ")
            else:
                parts.append(f"  {indicator}  ")

        display.update("".join(parts))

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
