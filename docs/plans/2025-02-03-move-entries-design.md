# Move Entries Between Plan and Blocker - Design

**Date:** 2025-02-03
**Status:** Design Complete, Pending Implementation

## Overview

The feature adds the ability to move individual entries between the "Plan" and "Blocker" sections. This addresses the common workflow where a planned item becomes a blocker, or a blocker gets resolved and becomes a planned action.

**User Flow:**
1. User navigates to an entry in either Plan or Blocker list
2. User selects the entry (using arrow keys)
3. User presses `m` to move the entry to the other section
4. Entry disappears from current list and appears at the bottom of the other list
5. Focus follows the moved entry to the new section

## Requirements

- **Functional:** Move entries between plan and blocker sections
- **Position:** Moved entries are added to the bottom of the destination list
- **Date Restriction:** Only allow moves on today's entries (consistent with add/edit)
- **No Undo:** Simple operation - user can move again if needed
- **Trigger:** Keyboard only (`m` key)

## Architecture

### Database Layer (`db.py`)

Add a new method to update an entry's section:

```python
def move_entry(self, entry_id: int, new_section: str) -> None:
    """Move an entry to a different section.

    Args:
        entry_id: ID of the entry to move.
        new_section: Destination section ('plan' or 'blocker').

    Raises:
        RuntimeError: If database is not initialized.
    """
    if not self.conn:
        raise RuntimeError("Database not initialized")

    cursor = self.conn.cursor()
    cursor.execute(
        "UPDATE entries SET section = ? WHERE id = ?",
        (new_section, entry_id),
    )
    self.conn.commit()
```

### Entry List Widget (`entry_list.py`)

Add a method to trigger the move action:

```python
def move_selected(self) -> None:
    """Move the currently selected entry to another section."""
    selected = self.get_selected_entry()
    if selected:
        self.on_entry_action("move", selected.id)
```

### App Layer (`app.py`)

Add action handler and update entry action handler:

```python
# In BINDINGS, add:
Binding("m", "move_entry", "Move entry", priority=True),

# New action:
def action_move_entry(self) -> None:
    """Move selected entry to the other section."""
    # Only allow moves on today's date
    if self.selected_date != date.today():
        return

    entry_list = self.get_focused_list()
    if entry_list:
        entry_list.move_selected()

# Update handle_entry_action:
def handle_entry_action(self, action: str, entry_id: int) -> None:
    """Handle action on an entry."""
    if action == "toggle":
        self.db.toggle_done(entry_id)
        self.load_entries()
    elif action == "delete":
        self.db.delete_entry(entry_id)
        self.load_entries()
    elif action == "move":
        # Determine destination section
        dest = "blocker" if self.focused_section == "plan" else "plan"
        self.db.move_entry(entry_id, dest)
        # Switch focus to follow the entry
        self.focused_section = dest
        self.load_entries()
    elif action == "edit":
        # TODO: Implement inline editing
        pass
```

### Help Screen (`help_screen.py`)

Add a new row in "Entry Actions" section:

```python
with Horizontal(classes="help-row"):
    yield Static("m", classes="help-key")
    yield Static("Move to other section (plan ↔ blocker)", classes="help-desc")
```

## Data Flow

```
1. User presses 'm' key
   ↓
2. Textual invokes WdydApp.action_move_entry()
   ↓
3. App checks: Is selected_date == today?
   - No → Silently return (do nothing)
   - Yes → Continue
   ↓
4. App gets focused EntryList via get_focused_list()
   ↓
5. App calls entry_list.move_selected()
   ↓
6. EntryList.get_selected_entry() returns the Entry
   ↓
7. EntryList calls on_entry_action("move", entry.id)
   ↓
8. App's handle_entry_action() receives the action
   ↓
9. App determines destination section:
   - If current is "plan" → destination is "blocker"
   - If current is "blocker" → destination is "plan"
   ↓
10. App calls db.move_entry(entry_id, destination_section)
   ↓
11. Database executes: UPDATE entries SET section = ? WHERE id = ?
   ↓
12. App calls load_entries() to refresh both lists
   ↓
13. App sets focused_section = destination (follow the entry)
   ↓
14. UI updates - entry now appears in destination list
```

## Error Handling

1. **No entries in list:** `get_selected_entry()` returns `None`, callback is never invoked - no error needed.

2. **Database failure:** Existing behavior - errors propagate and crash the app.

3. **Race condition:** Unlikely in single-user TUI; if it occurs, entry simply doesn't move.

4. **Past date guard:** Silently ignore move attempts on past dates (consistent with command input behavior).

## Testing Strategy

### Unit Tests (`tests/unit/test_db.py`)

```python
def test_move_entry_plan_to_blocker(db):
    """Test moving an entry from plan to blocker section."""
    entry_id = db.add_entry("2024-01-01", "plan", "Test item")
    db.move_entry(entry_id, "blocker")

    entries = db.get_entries_by_date("2024-01-01", "blocker")
    assert len(entries) == 1
    assert entries[0]["section"] == "blocker"

def test_move_entry_blocker_to_plan(db):
    """Test moving an entry from blocker to plan section."""
    entry_id = db.add_entry("2024-01-01", "blocker", "Blocker item")
    db.move_entry(entry_id, "plan")

    entries = db.get_entries_by_date("2024-01-01", "plan")
    assert len(entries) == 1

def test_move_entry_nonexistent(db):
    """Test moving a non-existent entry raises no error."""
    # Should silently do nothing if entry doesn't exist
    db.move_entry(9999, "blocker")  # No error
```

### Integration Tests (`tests/integration/test_app.py`)

```python
async def test_move_entry_keyboard_today(app):
    """Test moving entry via keyboard when on today's date."""
    # Add plan entry
    app.add_entry("plan", "Test plan")

    # Select and move
    app.action_move_entry()

    # Verify moved to blocker
    blockers = app.query_one("#blocker-list", EntryList).entries
    assert len(blockers) == 1
    assert blockers[0].section == "blocker"

    # Verify focus switched
    assert app.focused_section == "blocker"

async def test_move_entry_disabled_past_date(app):
    """Test that move is silently ignored for past dates."""
    app.add_entry("plan", "Test plan")
    app.selected_date = date(2024, 1, 1)  # Past date

    # Should not raise, should not move
    app.action_move_entry()

    # Entry still in plan
    plans = app.query_one("#plan-list", EntryList).entries
    assert len(plans) == 1
    assert app.focused_section == "plan"
```

### Widget Tests (`tests/widgets/test_entry_list.py`)

```python
def test_move_selected_calls_callback(entry_list):
    """Test that move_selected triggers the action callback."""
    entry = Entry(
        id=1,
        date="2024-01-01",
        section="plan",
        text="Test",
        done=False,
        created_at=datetime.now()
    )
    entry_list.set_entries([entry])

    actions = []
    entry_list.on_entry_action = lambda action, id: actions.append((action, id))

    entry_list.move_selected()
    assert actions == [("move", 1)]

def test_move_selected_no_entries(entry_list):
    """Test that move_selected with no entries doesn't call callback."""
    actions = []
    entry_list.on_entry_action = lambda action, id: actions.append((action, id))

    entry_list.move_selected()
    assert actions == []
```

## Implementation Files Summary

| File | Changes |
|------|---------|
| `src/wdyd/db.py` | Add `move_entry(entry_id, new_section)` method (~5 lines) |
| `src/wdyd/widgets/entry_list.py` | Add `move_selected()` method (~5 lines) |
| `src/wdyd/app.py` | Add `action_move_entry()` handler, update `handle_entry_action()`, add binding (~15 lines) |
| `src/wdyd/widgets/help_screen.py` | Add help row for 'm' key (~3 lines) |
| `tests/unit/test_db.py` | Add database move tests (~15 lines) |
| `tests/integration/test_app.py` | Add integration tests (~20 lines) |
| `tests/widgets/test_entry_list.py` | Add widget tests (~10 lines) |

**Estimated Changes:** ~73 lines of code (implementation + tests)

**No Breaking Changes:** This is purely additive - existing functionality remains unchanged.

## Success Criteria

The feature is complete when:
1. Pressing `m` on a selected entry moves it to the other section
2. Move only works on today's date (silently ignored on past dates)
3. Entry appears at bottom of destination list
4. Focus switches to the destination section after move
5. Help screen shows the new keyboard shortcut
6. All new tests pass
7. Coverage remains ≥80%
