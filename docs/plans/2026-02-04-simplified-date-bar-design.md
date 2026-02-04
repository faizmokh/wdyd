# Simplified Date Bar Design

## Overview

Simplify the WeekBar widget to display a single selected date instead of a 7-day window. This aligns with the today-focused UX philosophy where today is the primary focus and users can navigate to any past date.

## Visual Design

The WeekBar becomes a simple date indicator showing only the currently selected date.

**Display format:**
```
◀ Mon Feb 7 ●
```

**Components:**
- Left arrow (`◀`): Always shown, indicates backward navigation available
- Date: `Mon Feb 7` format using abbreviated day and month
- Entry indicator: `●` if has entries, `○` if empty

**Styling:**
- Selected day: Bold cyan (`[bold cyan]Mon Feb 7[/bold cyan]`)
- Today (when not selected): Cyan (`[cyan]Mon Feb 7[/cyan]`)
- Right arrow: Hidden when on today (already implemented)

**Examples:**
```
◀ Mon Feb 7 ●     # Today with entries
◀ Thu Feb 1 ○     # Past date without entries
Mon Feb 7 ●       # Today (left arrow hidden when at min? No, left always shown)
```

## Architecture

### State (unchanged)
- `selected_date`: Currently selected date (reactive)
- `has_entries`: Callback to check if a date has entries
- `max_date`: Maximum date for navigation (today)

### Display Logic

`update_display()` method:
```python
def update_display(self) -> None:
    """Update the week bar display based on current selected date."""
    display = self.query_one("#week-display", Static)

    # Format the date
    day_name = self.selected_date.strftime("%a")
    month_name = self.selected_date.strftime("%b")
    day_num = self.selected_date.day

    # Check for entries
    has_entry = self.has_entries(self.selected_date)
    indicator = "●" if has_entry else "○"

    # Build display
    parts = ["◀ "]

    # Apply styling
    today = date.today()
    if self.selected_date == today:
        parts.append(f"[bold cyan]{day_name} {month_name} {day_num}[/bold cyan]")
    else:
        parts.append(f"{day_name} {month_name} {day_num}")

    parts.append(f" {indicator}")

    display.update("".join(parts))
```

### Navigation Behavior

**Left arrow:**
- Always visible
- Always allows backward navigation (unrestricted)

**Right arrow:**
- Hidden when `selected_date >= max_date` (today)
- Shown when on past dates

**Jump to today (`t` key):**
- Sets `selected_date` to `date.today()`
- Hides right arrow

## Data Flow

**User navigates left:**
1. User presses left arrow key
2. `WdydApp.action_navigate_left()` calls `WeekBar.navigate_day(-1)`
3. `navigate_day()` calculates `new_date = selected_date - 1`
4. `new_date <= max_date` check passes (always true for backward)
5. `selected_date` reactive updates
6. `watch_selected_date()` triggers `update_display()`
7. WeekBar re-renders with new date

**User navigates right (when not on today):**
1. User presses right arrow key
2. `WdydApp.action_navigate_right()` calls `WeekBar.navigate_day(1)`
3. `navigate_day()` calculates `new_date = selected_date + 1`
4. Check: `new_date > max_date?` (today is max_date)
   - Yes: Return early, don't update `selected_date`
   - No: Update `selected_date`
5. If updated, `watch_selected_date()` triggers `update_display()`
6. WeekBar re-renders with new date

**User jumps to today (presses 't'):**
1. User presses 't' key
2. `WdydApp.action_jump_to_today()` calls `WeekBar.navigate_to_today()`
3. `selected_date` set to `date.today()`
4. `watch_selected_date()` triggers `update_display()`
5. WeekBar re-renders with today's date (bold cyan)

## Error Handling & Edge Cases

1. **First entry ever created** - Database is empty
   - No special handling needed
   - Entry indicator shows ○ until entry is added

2. **Date far in the past** - User navigates to months/years ago
   - Date format works for any date
   - Entry indicator works via `has_entries()` callback

3. **Leap years, end of month**
   - `strftime()` handles all calendar edge cases automatically

4. **App launched at midnight** - Today date changes while app is running
   - `max_date` is set at app launch, doesn't update dynamically
   - Acceptable for now; user can relaunch if needed

5. **`has_entries()` callback fails** - Database error
   - Callback should handle internally and return False on error
   - WeekBar assumes valid callback

6. **Locale differences** - Long day/month names
   - We use abbreviated format: "Mon Feb 7"
   - Consistent width, fits in terminal

## Testing Strategy

### Unit Tests (`tests/widgets/test_week_bar.py`)

1. **Display tests**
   - `test_weekbar_displays_selected_date_formatted`: Verifies "Day Mon DD" format
   - `test_weekbar_shows_today_bold_cyan`: Today is highlighted when selected
   - `test_weekbar_shows_entry_indicator`: ● when has entries, ○ when doesn't
   - `test_weekbar_shows_left_arrow_always`: Left arrow always present

2. **Navigation tests**
   - `test_navigate_day_decrements_date`: Left navigation works
   - `test_navigate_day_increments_until_today`: Right navigation works until today
   - `test_navigate_day_blocked_beyond_today`: Right navigation blocked at today

3. **Edge case tests**
   - `test_weekbar_handles_dates_far_in_past`: Display works for old dates
   - `test_weekbar_handles_leap_year_dates`: Feb 29 displays correctly
   - `test_weekbar_handles_end_of_month`: Month transitions work

### Integration Tests (`tests/integration/test_app_commands.py`)

Update existing navigation tests:
- App displays single date, not week bar
- Navigation updates the displayed date correctly
- Today is the maximum navigable date

### Manual Testing Checklist

- Launch app, verify today's date shown
- Navigate left, verify date changes and entry indicator updates
- Navigate right from past, verify works until today
- Try to navigate past today, verify blocked (right arrow hidden)
- Press 't' to jump to today
- Navigate far back (months/years), verify display still works

## Implementation Tasks

### Task 1: Simplify WeekBar display logic
- Modify `update_display()` to show single date instead of 7-day window
- Format: "◀ Day Mon DD ●" with entry indicator
- Keep bold cyan for selected day, cyan for today

**File:** `src/wdyd/widgets/week_bar.py`

### Task 2: Update tests
- Remove tests for week window behavior
- Add new tests for single-date display
- Update integration tests

**Files:**
- `tests/widgets/test_week_bar.py`
- `tests/integration/test_app_commands.py`

### Task 3: Verify and clean up
- Run full test suite
- Manual testing
- Remove any unused code from week bar logic

## Files to Modify

- `src/wdyd/widgets/week_bar.py` - Simplify `update_display()`
- `tests/widgets/test_week_bar.py` - Rewrite tests
- `tests/integration/test_app_commands.py` - Update navigation tests

## Benefits

1. **Simpler codebase** - Removes complex week window logic
2. **Clearer UX** - Always shows exactly which date you're on
3. **Consistent with today-focused philosophy** - Today is the anchor, past dates are navigable
4. **Works for any date** - No limitation to 7-day window
5. **Easier to maintain** - Less code, fewer edge cases
