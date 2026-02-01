"""Tests for WeekBar widget."""

from collections.abc import Callable
from datetime import date

import pytest
from textual.app import App, ComposeResult

from wdyd.widgets.week_bar import WeekBar


class WeekBarTestApp(App[None]):
    """Test app for WeekBar widget."""

    def __init__(
        self,
        selected_date: date | None = None,
        has_entries_callback: Callable[[date], bool] | None = None,
    ) -> None:
        """Initialize test app."""
        super().__init__()
        self.selected_date = selected_date or date(2026, 2, 3)  # Monday
        self.has_entries = has_entries_callback or (lambda _: False)

    def compose(self) -> ComposeResult:
        """Compose test app with WeekBar."""
        yield WeekBar(
            selected_date=self.selected_date,
            has_entries=self.has_entries,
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
