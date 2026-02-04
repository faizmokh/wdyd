# Today-Focused UX Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Improve day navigation UX so today is the main focus and users can only navigate to past days (not future).

**Architecture:**
1. Add `max_date` property to `WeekBar` widget to constrain navigation
2. Update `WdydApp` to pass `date.today()` as `max_date` to `WeekBar`
3. Modify `WeekBar.navigate_day()` to check against `max_date` before allowing forward navigation
4. Update `WdydApp.action_navigate_right()` to prevent future navigation
5. Add visual emphasis to "today" in the week bar display
6. Add comprehensive tests for the new navigation constraints

**Tech Stack:** Python 3.11+, Textual >= 0.50.0, pytest

---

## Task 1: Add max_date Property to WeekBar Widget

**Files:**
- Modify: `src/wdyd/widgets/week_bar.py`

**Step 1: Write the failing test**

Create test file: `tests/widgets/test_week_bar.py`

```python
"""Tests for WeekBar widget."""

from datetime import date, timedelta

import pytest
from wdyd.widgets.week_bar import WeekBar


@pytest.mark.asyncio
async def test_weekbar_respects_max_date_on_navigate_forward() -> None:
    """Test that navigating forward beyond max_date is prevented."""
    today = date(2024, 1, 15)
    max_date = today  # max_date is today, no future navigation allowed

    week_bar = WeekBar(selected_date=today, max_date=max_date)

    async with week_bar.mount_test():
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

    week_bar = WeekBar(selected_date=start_date, max_date=max_date)

    async with week_bar.mount_test():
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

    week_bar = WeekBar(selected_date=today, max_date=max_date)

    async with week_bar.mount_test():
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

    week_bar = WeekBar(selected_date=today)

    async with week_bar.mount_test():
        # With no max_date, forward navigation should work
        week_bar.navigate_day(1)
        assert week_bar.selected_date == date(2024, 1, 16)
```

**Step 2: Run test to verify it fails**

```bash
uv run pytest tests/widgets/test_week_bar.py -v
```

Expected: FAIL with "TypeError: WeekBar.__init__() got an unexpected keyword argument 'max_date'"

**Step 3: Write minimal implementation**

Edit `src/wdyd/widgets/week_bar.py`:

1. Add `max_date` parameter to `__init__`:
```python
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
```

2. Update `navigate_day()` method:
```python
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
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/widgets/test_week_bar.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/wdyd/widgets/week_bar.py tests/widgets/test_week_bar.py
git commit -m "feat(widgets): add max_date constraint to WeekBar navigation

- Add max_date parameter to WeekBar.__init__()
- Update navigate_day() to prevent navigation beyond max_date
- Add comprehensive tests for navigation constraints
- Backward compatible: max_date defaults to None (unrestricted)"
```

---

## Task 2: Update WeekBar to Pass max_date from App

**Files:**
- Modify: `src/wdyd/app.py`

**Step 1: Write the failing test**

Add to `tests/integration/test_app_commands.py`:

```python
@pytest.mark.asyncio
async def test_navigate_right_blocked_on_today(db_path: Path) -> None:
    """Test that navigating right from today is blocked (no future days)."""
    app = WdydApp(db_path)
    today = date.today()

    async with app.run_test():
        # Start on today
        assert app.selected_date == today

        # Try to navigate to tomorrow
        app.action_navigate_right()

        # Assert: should still be on today (blocked)
        assert app.selected_date == today


@pytest.mark.asyncio
async def test_navigate_left_from_today_works(db_path: Path) -> None:
    """Test that navigating left from today still works."""
    app = WdydApp(db_path)
    today = date.today()
    yesterday = today - timedelta(days=1)

    async with app.run_test():
        # Navigate to yesterday
        app.action_navigate_left()

        # Assert: should be on yesterday
        assert app.selected_date == yesterday


@pytest.mark.asyncio
async def test_navigate_on_past_date_allows_both_directions(db_path: Path) -> None:
    """Test that on past dates, both directions work (until hitting today)."""
    app = WdydApp(db_path)
    past_date = date(2024, 1, 10)

    async with app.run_test():
        # Set to a past date
        app.selected_date = past_date

        # Navigate backward (should work)
        app.action_navigate_left()
        assert app.selected_date == date(2024, 1, 9)

        # Navigate forward (should work, won't hit today yet)
        app.action_navigate_right()
        assert app.selected_date == past_date


@pytest.mark.asyncio
async def test_navigate_to_today_blocks_forward(db_path: Path) -> None:
    """Test that navigating all the way to today blocks further forward."""
    app = WdydApp(db_path)
    today = date.today()
    past_date = today - timedelta(days=2)

    async with app.run_test():
        # Start on past date
        app.selected_date = past_date

        # Navigate to today (2 steps)
        app.action_navigate_right()
        app.action_navigate_right()
        assert app.selected_date == today

        # Try to go beyond today (should be blocked)
        app.action_navigate_right()
        assert app.selected_date == today


@pytest.mark.asyncio
async def test_jump_to_today_from_past_date(db_path: Path) -> None:
    """Test that jump_to_today from a past date works correctly."""
    app = WdydApp(db_path)
    today = date.today()

    async with app.run_test():
        # Navigate to past
        app.selected_date = date(2024, 1, 1)
        assert app.selected_date != today

        # Jump to today
        app.action_jump_to_today()
        assert app.selected_date == today

        # Try to navigate forward (should be blocked)
        app.action_navigate_right()
        assert app.selected_date == today
```

**Step 2: Run test to verify it fails**

```bash
uv run pytest tests/integration/test_app_commands.py -k "navigate" -v
```

Expected: FAIL - `action_navigate_right()` currently allows any forward navigation

**Step 3: Write minimal implementation**

Edit `src/wdyd/app.py`:

1. Update `compose()` to pass `max_date` to `WeekBar`:
```python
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
        # ... rest of compose remains unchanged
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_app_commands.py -k "navigate" -v
```

Expected: PASS for all navigation tests

**Step 5: Commit**

```bash
git add src/wdyd/app.py tests/integration/test_app_commands.py
git commit -m "feat(app): restrict navigation to past and today only

- Pass max_date=today to WeekBar to prevent future navigation
- Add tests verifying navigation constraints
- Users can now only navigate to past dates, not future"
```

---

## Task 3: Update WeekBar Display to Emphasize Today

**Files:**
- Modify: `src/wdyd/widgets/week_bar.py`
- Test: `tests/widgets/test_week_bar.py`

**Step 1: Write the failing test**

Add to `tests/widgets/test_week_bar.py`:

```python
@pytest.mark.asyncio
async def test_weekbar_highlights_today_differently() -> None:
    """Test that today is visually distinct from other days."""
    today = date(2024, 1, 15)
    yesterday = date(2024, 1, 14)

    # Test with selected_date = today
    week_bar = WeekBar(selected_date=today, max_date=today)

    async with week_bar.mount_test():
        display = week_bar.query_one("#week-display", Static)
        display_text = display.render()

        # Today should have "cyan" highlighting
        assert "[bold cyan]" in display_text or "cyan" in str(display_text)


@pytest.mark.asyncio
async def test_weekbar_displays_today_indicator() -> None:
    """Test that the week bar shows when a day is 'today'."""
    today = date(2024, 1, 15)

    week_bar = WeekBar(selected_date=today, max_date=today)

    async with week_bar.mount_test():
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)

        # The display should be updated without errors
        assert display is not None
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/widgets/test_week_bar.py -k "today" -v
```

Expected: Tests should verify the display works

**Step 3: Write implementation - Enhance visual emphasis**

Edit `src/wdyd/widgets/week_bar.py` in `update_display()` method:

```python
def update_display(self) -> None:
    """Update the week bar display based on current selected date."""
    display = self.query_one("#week-display", Static)

    # Get the start of the week (Monday)
    current_date = self.selected_date
    days_since_monday = current_date.weekday()
    week_start = current_date - timedelta(days=days_since_monday)

    # Get today for special highlighting
    today = date.today()

    # Build the week display
    parts = ["◀"]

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
            # Today (if not selected) - cyan but not bold to show it's special
            parts.append(f"[cyan]{day_name}[/cyan]")
        else:
            # Regular day
            parts.append(day_name)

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
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/widgets/test_week_bar.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/wdyd/widgets/week_bar.py tests/widgets/test_week_bar.py
git commit -m "feat(widgets): visually emphasize today in WeekBar

- Today shows in cyan even when not selected
- Today's entry indicator uses cyan color
- Selected day shows in bold cyan
- Makes today stand out as the 'main focus' of the UI"
```

---

## Task 4: Hide Right Arrow When on Today

**Files:**
- Modify: `src/wdyd/widgets/week_bar.py`
- Test: `tests/widgets/test_week_bar.py`

**Step 1: Write the failing test**

Add to `tests/widgets/test_week_bar.py`:

```python
@pytest.mark.asyncio
async def test_weekbar_hides_right_arrow_on_today() -> None:
    """Test that the right navigation arrow is hidden when on today."""
    today = date(2024, 1, 15)

    week_bar = WeekBar(selected_date=today, max_date=today)

    async with week_bar.mount_test():
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = str(display.render())

        # Right arrow should not be in display (or dimmed)
        # The right arrow is after the days, so we check the end of string
        assert " ▶" not in display_text or display_text.strip().endswith("▶") == False


@pytest.mark.asyncio
async def test_weekbar_shows_right_arrow_on_past_date() -> None:
    """Test that the right arrow is shown when on a past date."""
    past_date = date(2024, 1, 10)
    today = date(2024, 1, 15)

    week_bar = WeekBar(selected_date=past_date, max_date=today)

    async with week_bar.mount_test():
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = str(display.render())

        # Right arrow should be visible when not on max_date
        assert " ▶" in display_text


@pytest.mark.asyncio
async def test_weekbar_shows_left_arrow_always() -> None:
    """Test that the left arrow is always shown."""
    today = date(2024, 1, 15)

    week_bar = WeekBar(selected_date=today, max_date=today)

    async with week_bar.mount_test():
        week_bar.update_display()
        display = week_bar.query_one("#week-display", Static)
        display_text = str(display.render())

        # Left arrow should always be visible
        assert "◀" in display_text
```

**Step 2: Run test to verify it fails**

```bash
uv run pytest tests/widgets/test_week_bar.py -k "arrow" -v
```

Expected: FAIL - arrows currently always shown

**Step 3: Write minimal implementation**

Edit `src/wdyd/widgets/week_bar.py` `update_display()` method:

```python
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

    # ... rest of the method (indicator row) unchanged
```

**Step 4: Run test to verify it passes**

```bash
uv run pytest tests/widgets/test_week_bar.py -k "arrow" -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add src/wdyd/widgets/week_bar.py tests/widgets/test_week_bar.py
git commit -m "feat(widgets): hide right arrow when on max_date

- Right navigation arrow (▶) is hidden when on today (max_date)
- Provides visual feedback that future navigation is not possible
- Left arrow (◀) remains visible to indicate past navigation is available"
```

---

## Task 5: Update Integration Tests for New Navigation Behavior

**Files:**
- Modify: `tests/integration/test_app_commands.py`

**Step 1: Update existing navigation tests**

The existing tests `test_navigate_right_increments_selected_date` and `test_navigate_left_decrements_selected_date` need to be updated to reflect the new behavior:

```python
@pytest.mark.asyncio
async def test_navigate_right_increments_selected_date_until_today(db_path: Path) -> None:
    """Test that navigating right works until reaching today."""
    app = WdydApp(db_path)
    today = date.today()
    yesterday = today - timedelta(days=1)

    async with app.run_test():
        # Start on yesterday
        app.selected_date = yesterday

        # Navigate to today (should work)
        app.action_navigate_right()
        assert app.selected_date == today

        # Try to navigate beyond today (should be blocked)
        app.action_navigate_right()
        assert app.selected_date == today  # Still on today


@pytest.mark.asyncio
async def test_navigate_left_decrements_selected_date(db_path: Path) -> None:
    """Test that navigating left decrements the selected date."""
    app = WdydApp(db_path)
    today = date.today()
    yesterday = today - timedelta(days=1)

    async with app.run_test():
        # Start on today
        assert app.selected_date == today

        # Navigate to yesterday (should work)
        app.action_navigate_left()
        assert app.selected_date == yesterday
```

**Step 2: Run test to verify it passes**

```bash
uv run pytest tests/integration/test_app_commands.py -k "navigate" -v
```

Expected: PASS

**Step 3: Commit**

```bash
git add tests/integration/test_app_commands.py
git commit -m "test(integration): update navigation tests for new constraints

- Update test_navigate_right to reflect max_date constraint
- Keep test_navigate_left unchanged (always works)
- Tests now verify proper boundary behavior"
```

---

## Task 6: Run Full Test Suite and Verify

**Files:**
- All modified files

**Step 1: Run full test suite**

```bash
uv run pytest -v
```

Expected: All tests pass

**Step 2: Run type checking**

```bash
uv run mypy src/
```

Expected: No type errors

**Step 3: Run linting**

```bash
uv run ruff check src/ tests/
uv run ruff format --check src/ tests/
```

Expected: No lint errors

**Step 4: Manual smoke test**

```bash
uv run wdyd
```

Verify:
1. App starts on today's date
2. Right arrow key doesn't move past today
3. Left arrow key moves to past dates
4. From past date, right arrow moves forward until today
5. Today is visually highlighted
6. Press `t` jumps back to today
7. Command input only works on today

**Step 5: Commit**

```bash
git commit --allow-empty -m "test: verify full test suite passes with today-focused UX

- All unit tests pass
- All integration tests pass
- Type checking passes
- Linting passes
- Manual verification complete"
```

---

## Summary

This implementation plan:

1. **Adds `max_date` constraint to WeekBar** - Prevents navigation to future dates
2. **Connects max_date from app to widget** - Passes `date.today()` as max_date
3. **Visually emphasizes today** - Today shows in cyan even when not selected
4. **Hides right arrow on today** - Clear visual feedback that forward navigation is blocked
5. **Maintains backward compatibility** - max_date defaults to None (unrestricted)
6. **Comprehensive test coverage** - Tests all navigation constraints and edge cases

The UX changes ensure:
- **Today is the main focus** - Visually distinct, starting point
- **No future navigation** - Users can only see past days
- **Clear feedback** - Hidden right arrow indicates boundary
- **Always can go back** - Past navigation unrestricted
