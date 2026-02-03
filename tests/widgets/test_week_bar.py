"""Tests for WeekBar widget."""

from collections.abc import Callable
from datetime import date, timedelta

import pytest
from textual.app import App, ComposeResult
from textual.widgets import Static

from wdyd.widgets.week_bar import WeekBar


class WeekBarTestApp(App[None]):
    """Test app for WeekBar widget."""

    def __init__(
        self,
        selected_date: date | None = None,
        has_entries_callback: Callable[[date], bool] | None = None,
        max_date: date | None = None,
    ) -> None:
        """Initialize test app."""
        super().__init__()
        self.selected_date = selected_date or date(2026, 2, 3)  # Monday
        self.has_entries = has_entries_callback or (lambda _: False)
        self.max_date = max_date

    def compose(self) -> ComposeResult:
        """Compose test app with WeekBar."""
        yield WeekBar(
            selected_date=self.selected_date,
            has_entries=self.has_entries,
            max_date=self.max_date,
        )


@pytest.mark.asyncio
async def test_week_bar_initialization():
    """Test WeekBar initializes with correct date."""
    test_date = date(2026, 2, 5)  # Wednesday
    app = WeekBarTestApp(selected_date=test_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        assert week_bar.selected_date == test_date


@pytest.mark.asyncio
async def test_week_bar_displays_current_week():
    """Test WeekBar displays all days of the week."""
    test_date = date(2026, 2, 3)  # Monday
    app = WeekBarTestApp(selected_date=test_date)
    async with app.run_test() as _pilot:
        await _pilot.pause()
        week_bar = app.query_one(WeekBar)
        # The week bar should have been updated
        # Check that we can navigate and it works
        assert week_bar.selected_date == test_date


@pytest.mark.asyncio
async def test_week_bar_navigate_forward():
    """Test navigating to next day."""
    test_date = date(2026, 2, 3)  # Monday
    app = WeekBarTestApp(selected_date=test_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.navigate_day(1)
        assert week_bar.selected_date == date(2026, 2, 4)  # Tuesday


@pytest.mark.asyncio
async def test_week_bar_navigate_backward():
    """Test navigating to previous day."""
    test_date = date(2026, 2, 3)  # Monday
    app = WeekBarTestApp(selected_date=test_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.navigate_day(-1)
        assert week_bar.selected_date == date(2026, 2, 2)  # Sunday


@pytest.mark.asyncio
async def test_week_bar_jump_to_today():
    """Test jumping to today's date."""
    past_date = date(2026, 1, 15)
    app = WeekBarTestApp(selected_date=past_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.navigate_to_today()
        assert week_bar.selected_date == date.today()


@pytest.mark.asyncio
async def test_week_bar_shows_entry_indicators():
    """Test WeekBar uses has_entries callback."""

    entries_checked = []

    def has_entries(check_date: date) -> bool:
        entries_checked.append(check_date)
        # Only Monday has entries
        return check_date == date(2026, 2, 3)

    test_date = date(2026, 2, 3)  # Monday
    app = WeekBarTestApp(selected_date=test_date, has_entries_callback=has_entries)
    async with app.run_test() as _pilot:
        await _pilot.pause()
        week_bar = app.query_one(WeekBar)
        # Force update to trigger has_entries callback
        week_bar.update_display()

        # Should have called has_entries for days in the week
        assert len(entries_checked) > 0


@pytest.mark.asyncio
async def test_weekbar_respects_max_date_on_navigate_forward() -> None:
    """Test that navigating forward beyond max_date is prevented."""
    today = date(2024, 1, 15)
    max_date = today  # max_date is today, no future navigation allowed

    app = WeekBarTestApp(selected_date=today, max_date=max_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        # Try to navigate to tomorrow
        week_bar.navigate_day(1)  # delta=1 means next day

        # Assert: date should not change (blocked at max_date)
        assert week_bar.selected_date == today
        assert week_bar.selected_date == max_date


@pytest.mark.asyncio
async def test_weekbar_allows_navigation_up_to_max_date() -> None:
    """Test that navigation is allowed up to (but not beyond) max_date."""
    start_date = date(2024, 1, 10)
    max_date = date(2024, 1, 15)

    app = WeekBarTestApp(selected_date=start_date, max_date=max_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        # Navigate to max_date (should be allowed)
        for _ in range(5):
            week_bar.navigate_day(1)

        # Assert: should reach max_date
        assert week_bar.selected_date == max_date

        # Try to go one more day (should be blocked)
        week_bar.navigate_day(1)
        assert week_bar.selected_date == max_date


@pytest.mark.asyncio
async def test_weekbar_allows_backward_navigation_unrestricted() -> None:
    """Test that backward navigation is never restricted."""
    today = date(2024, 1, 15)
    max_date = today

    app = WeekBarTestApp(selected_date=today, max_date=max_date)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        # Navigate backward (should always be allowed)
        week_bar.navigate_day(-1)
        assert week_bar.selected_date == date(2024, 1, 14)

        # Navigate further back
        week_bar.navigate_day(-5)
        assert week_bar.selected_date == date(2024, 1, 9)


@pytest.mark.asyncio
async def test_weekbar_max_date_defaults_to_none() -> None:
    """Test that max_date defaults to None (unrestricted) for backward compat."""
    today = date(2024, 1, 15)

    app = WeekBarTestApp(selected_date=today)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        # With no max_date, forward navigation should work
        week_bar.navigate_day(1)
        assert week_bar.selected_date == date(2024, 1, 16)


@pytest.mark.asyncio
async def test_weekbar_highlights_today_differently() -> None:
    """Test that today is visually distinct from other days."""
    # Select yesterday so today is NOT selected
    yesterday = date.today() - timedelta(days=1)

    app = WeekBarTestApp(selected_date=yesterday)
    async with app.run_test() as _pilot:
        await _pilot.pause()
        week_bar = app.query_one(WeekBar)
        display = week_bar.query_one("#week-display", Static)

        # Today should have "cyan" highlighting even though it's not selected
        display_text = display.content
        # Today should be highlighted in cyan even though it's not selected
        # We should see "[cyan]Xxx[/cyan]" where Xxx is today's day name
        today_day_name = date.today().strftime("%a")
        assert f"[cyan]{today_day_name}[/cyan]" in display_text


@pytest.mark.asyncio
async def test_weekbar_displays_today_indicator() -> None:
    """Test that the week bar shows when a day is 'today' with cyan color."""
    # Select yesterday so today is NOT selected, allowing us to verify
    # that today's indicator is cyan regardless of selection state
    yesterday = date.today() - timedelta(days=1)

    app = WeekBarTestApp(selected_date=yesterday)
    async with app.run_test() as _pilot:
        await _pilot.pause()
        week_bar = app.query_one(WeekBar)
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)

        # Today's indicator should be highlighted in cyan
        # When today has entries, indicator is [cyan]●[/cyan]
        # When today has no entries, indicator is [cyan]○[/cyan]
        display_text = display.content
        assert "[cyan]●[/cyan]" in display_text or "[cyan]○[/cyan]" in display_text


@pytest.mark.asyncio
async def test_weekbar_hides_right_arrow_on_today() -> None:
    """Test that the right navigation arrow is hidden when on today."""
    today = date(2024, 1, 15)

    app = WeekBarTestApp(selected_date=today, max_date=today)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = display.content

        # Right arrow should not be in display
        assert " ▶" not in display_text


@pytest.mark.asyncio
async def test_weekbar_shows_right_arrow_on_past_date() -> None:
    """Test that the right arrow is shown when on a past date."""
    past_date = date(2024, 1, 10)
    today = date(2024, 1, 15)

    app = WeekBarTestApp(selected_date=past_date, max_date=today)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = display.content

        # Right arrow should be visible when not on max_date
        assert " ▶" in display_text


@pytest.mark.asyncio
async def test_weekbar_shows_left_arrow_always() -> None:
    """Test that the left arrow is always shown."""
    today = date(2024, 1, 15)

    app = WeekBarTestApp(selected_date=today, max_date=today)
    async with app.run_test() as _pilot:
        week_bar = app.query_one(WeekBar)
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = display.content

        # Left arrow should always be visible
        assert "◀" in display_text
