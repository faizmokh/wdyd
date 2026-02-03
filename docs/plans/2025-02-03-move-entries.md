# Move Entries Between Plan and Blocker - Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Allow users to move individual entries between Plan and Blocker sections via keyboard shortcut.

**Architecture:** Add database method to update entry section, wire up through existing entry action callback system, add keyboard binding with date guard, focus follows moved entry.

**Tech Stack:** Python 3.11+, Textual TUI framework, SQLite, pytest

---

## Task 1: Add Database `move_entry` Method

**Files:**
- Modify: `src/wdyd/db.py` (add after `toggle_done` method, around line 192)

**Step 1: Write the failing test**

Add to `tests/unit/test_db.py`:

```python
def test_move_entry_plan_to_blocker(db_with_entries):
    """Test moving an entry from plan to blocker section."""
    # Setup - get an entry from plan
    plan_entries = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    entry_id = plan_entries[0]["id"]

    # Act
    db_with_entries.move_entry(entry_id, "blocker")

    # Assert - entry moved to blocker
    blocker_entries = db_with_entries.get_entries_by_date("2024-01-01", "blocker")
    assert len(blocker_entries) == 1
    assert blocker_entries[0]["id"] == entry_id
    assert blocker_entries[0]["section"] == "blocker"

    # And removed from plan
    plan_after = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    assert len(plan_after) == 0


def test_move_entry_blocker_to_plan(db_with_entries):
    """Test moving an entry from blocker to plan section."""
    # Add a blocker entry
    entry_id = db_with_entries.add_entry("2024-01-01", "blocker", "Test blocker")

    # Act
    db_with_entries.move_entry(entry_id, "plan")

    # Assert
    plan_entries = db_with_entries.get_entries_by_date("2024-01-01", "plan")
    assert len(plan_entries) == 1
    assert plan_entries[0]["section"] == "plan"


def test_move_entry_nonexistent_id(db):
    """Test moving a non-existent entry does nothing."""
    # Should not raise - just no-op
    db.move_entry(9999, "blocker")
    # If we get here without exception, test passes
```

**Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/unit/test_db.py::test_move_entry_plan_to_blocker -v
```

Expected: `AttributeError: 'Database' object has no attribute 'move_entry'`

**Step 3: Write minimal implementation**

Add to `src/wdyd/db.py` after the `toggle_done` method (around line 192):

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

**Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/unit/test_db.py::test_move_entry_plan_to_blocker tests/unit/test_db.py::test_move_entry_blocker_to_plan tests/unit/test_db.py::test_move_entry_nonexistent_id -v
```

Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/wdyd/db.py tests/unit/test_db.py
git commit -m "feat(db): add move_entry method

Adds ability to move entries between plan and blocker sections.
Updates the section column in the database.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 2: Add EntryList `move_selected` Method

**Files:**
- Modify: `src/wdyd/widgets/entry_list.py` (add after `edit_selected` method, around line 242)

**Step 1: Write the failing test**

Add to `tests/widgets/test_entry_list.py`:

```python
def test_move_selected_calls_callback(entry_list):
    """Test that move_selected triggers the action callback with correct args."""
    entry = Entry(
        id=42,
        date="2024-01-01",
        section="plan",
        text="Test entry",
        done=False,
        created_at=datetime(2024, 1, 1, 12, 0),
    )
    entry_list.set_entries([entry])

    # Track callback invocations
    actions = []
    entry_list.on_entry_action = lambda action, id: actions.append((action, id))

    # Act
    entry_list.move_selected()

    # Assert
    assert actions == [("move", 42)]


def test_move_selected_no_entries(entry_list):
    """Test that move_selected with no entries doesn't call callback."""
    actions = []
    entry_list.on_entry_action = lambda action, id: actions.append((action, id))

    # Act with empty list
    entry_list.move_selected()

    # Assert - no callback invoked
    assert actions == []
```

**Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/widgets/test_entry_list.py::test_move_selected_calls_callback -v
```

Expected: `AttributeError: 'EntryList' object has no attribute 'move_selected'`

**Step 3: Write minimal implementation**

Add to `src/wdyd/widgets/entry_list.py` after the `edit_selected` method:

```python
def move_selected(self) -> None:
    """Move the currently selected entry to another section."""
    selected = self.get_selected_entry()
    if selected:
        self.on_entry_action("move", selected.id)
```

**Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/widgets/test_entry_list.py::test_move_selected_calls_callback tests/widgets/test_entry_list.py::test_move_selected_no_entries -v
```

Expected: Both tests PASS

**Step 5: Commit**

```bash
git add src/wdyd/widgets/entry_list.py tests/widgets/test_entry_list.py
git commit -m "feat(widgets): add move_selected to EntryList

Triggers the 'move' action callback for the currently selected entry.
No-op if no entry is selected.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 3: Add App `action_move_entry` Handler and Update `handle_entry_action`

**Files:**
- Modify: `src/wdyd/app.py` (BINDINGS around line 104, handle_entry_action around line 260)

**Step 1: Write the failing test**

Add to `tests/integration/test_app_commands.py`:

```python
async def test_move_entry_plan_to_blocker(app_with_entries):
    """Test moving an entry from plan to blocker via keyboard action."""
    app = app_with_entries

    # Add a plan entry
    app.add_entry("plan", "Item to move")

    # Get the entry ID
    plan_list = app.query_one("#plan-list", EntryList)
    entry_id = plan_list.entries[0].id

    # Act - trigger move action
    app.action_move_entry()

    # Assert - entry now in blocker list
    blocker_list = app.query_one("#blocker-list", EntryList)
    assert len(blocker_list.entries) == 1
    assert blocker_list.entries[0].id == entry_id
    assert blocker_list.entries[0].section == "blocker"

    # And removed from plan
    assert len(plan_list.entries) == 0

    # Focus switched to blocker
    assert app.focused_section == "blocker"


async def test_move_entry_blocker_to_plan(app_with_entries):
    """Test moving an entry from blocker to plan."""
    app = app_with_entries

    # Add a blocker entry
    app.add_entry("blocker", "Blocker to move")

    # Switch focus to blocker
    app.focused_section = "blocker"

    # Act
    app.action_move_entry()

    # Assert - now in plan
    plan_list = app.query_one("#plan-list", EntryList)
    assert len(plan_list.entries) == 1
    assert plan_list.entries[0].section == "plan"

    # Focus switched to plan
    assert app.focused_section == "plan"


async def test_move_entry_disabled_on_past_date(app_with_entries):
    """Test that move is silently ignored for past dates."""
    app = app_with_entries

    # Add a plan entry
    app.add_entry("plan", "Should not move")

    # Set date to past
    app.selected_date = date(2024, 1, 1)

    # Act - should be silently ignored
    app.action_move_entry()

    # Assert - entry still in plan
    plan_list = app.query_one("#plan-list", EntryList)
    assert len(plan_list.entries) == 1

    # Focus did not change
    assert app.focused_section == "plan"
```

**Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/integration/test_app_commands.py::test_move_entry_plan_to_blocker -v
```

Expected: `AttributeError: 'WdydApp' object has no attribute 'action_move_entry'`

**Step 3: Write minimal implementation**

First, add the binding to `BINDINGS` in `src/wdyd/app.py` (around line 104-115):

```python
BINDINGS: ClassVar = [
    Binding("up", "navigate_up", "Navigate up", show=False),
    Binding("down", "navigate_down", "Navigate down", show=False),
    Binding("left", "navigate_left", "Prev day", priority=True),
    Binding("right", "navigate_right", "Next day", priority=True),
    Binding("tab", "switch_section", "Switch section", show=False),
    Binding("x", "toggle_done", "Toggle done", priority=True),
    Binding("d", "delete_entry", "Delete", priority=True),
    Binding("m", "move_entry", "Move entry", priority=True),  # NEW
    Binding("t", "jump_to_today", "Today", priority=True),
    Binding("?", "help", "Help", priority=True),
    Binding("ctrl+c", "quit", "Quit", show=False),
]
```

Then add the action method (after `action_delete_entry`, around line 378):

```python
def action_move_entry(self) -> None:
    """Move selected entry to the other section."""
    # Only allow moves on today's date
    if self.selected_date != date.today():
        return

    entry_list = self.get_focused_list()
    if entry_list:
        entry_list.move_selected()
```

Then update `handle_entry_action` (around line 260) to handle the "move" action:

```python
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
```

**Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/integration/test_app_commands.py::test_move_entry_plan_to_blocker tests/integration/test_app_commands.py::test_move_entry_blocker_to_plan tests/integration/test_app_commands.py::test_move_entry_disabled_on_past_date -v
```

Expected: All 3 tests PASS

**Step 5: Commit**

```bash
git add src/wdyd/app.py tests/integration/test_app_commands.py
git commit -m "feat(app): add move entry keyboard action

Adds 'm' key binding to move entries between plan/blocker sections.
- Only works on today's date (silently ignored for past dates)
- Focus follows moved entry to destination section
- Integrates with existing entry action callback system

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 4: Update Help Screen

**Files:**
- Modify: `src/wdyd/widgets/help_screen.py` (Entry Actions section, around line 87-94)

**Step 1: Write the failing test**

Help screen changes are visual - we'll verify manually. No automated test needed for this step.

**Step 2: Implement the change**

Add to the "Entry Actions" section in `src/wdyd/widgets/help_screen.py` (after the `d` key row, around line 94):

```python
with Horizontal(classes="help-row"):
    yield Static("m", classes="help-key")
    yield Static("Move to other section (plan ↔ blocker)", classes="help-desc")
```

**Step 3: Verify manually**

Run the app and press `?` to see the help screen. Verify the new entry appears:

```bash
uv run wdyd
```

Press `?` and look for:
```
m: Move to other section (plan ↔ blocker)
```

**Step 4: Commit**

```bash
git add src/wdyd/widgets/help_screen.py
git commit -m "docs(help): add move entry shortcut to help screen

Documents the 'm' key for moving entries between sections.

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>"
```

---

## Task 5: Final Verification

**Step 1: Run full test suite**

```bash
uv run pytest --cov=src/wdyd --cov-report=term-missing
```

Expected: All tests pass, coverage ≥80%

**Step 2: Manual smoke test**

```bash
uv run wdyd
```

Verify:
1. Press `/plan Test item` - adds to plan
2. Press `m` - item moves to blocker
3. Press `m` again - item moves back to plan
4. Press `←` (go to past date)
5. Press `m` - nothing happens (date guard working)
6. Press `→` (back to today)
7. Press `?` - help shows 'm' key

**Step 3: Run quality checks**

```bash
uv run ruff check src/ tests/
uv run ruff format src/ tests/ --check
uv run mypy src/
```

Expected: No errors

**Step 4: Final commit if any fixes needed**

(Only if issues found in testing)

---

## Success Criteria

- [ ] Database `move_entry` method works correctly
- [ ] EntryList `move_selected` triggers callback
- [ ] Pressing `m` moves entry to other section
- [ ] Focus follows moved entry
- [ ] Move only works on today's date
- [ ] Help screen documents the feature
- [ ] All tests pass
- [ ] Coverage ≥80%
- [ ] Quality checks pass (ruff, mypy)
