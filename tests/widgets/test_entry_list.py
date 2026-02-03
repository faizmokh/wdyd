"""Tests for EntryList widget."""

from datetime import date, datetime

import pytest
from textual.app import App, ComposeResult

from wdyd.models import Entry
from wdyd.widgets.entry_list import EntryList


class EntryListTestApp(App[None]):
    """Test app for EntryList widget."""

    def __init__(self, section: str = "plan") -> None:
        """Initialize test app."""
        super().__init__()
        self.section = section
        self.last_action: tuple[str, int] | None = None

    def compose(self) -> ComposeResult:
        """Compose test app with EntryList."""
        yield EntryList(
            section=self.section,
            current_date=date(2026, 2, 3),
            on_entry_action=self.handle_action,
        )

    def handle_action(self, action: str, entry_id: int) -> None:
        """Record action for testing."""
        self.last_action = (action, entry_id)


def create_sample_entries() -> list[Entry]:
    """Create sample entries for testing."""
    return [
        Entry(
            id=1,
            date="2026-02-03",
            section="plan",
            text="Fix authentication bug",
            done=False,
            created_at=datetime(2026, 2, 3, 10, 0),
        ),
        Entry(
            id=2,
            date="2026-02-03",
            section="plan",
            text="Review PR #123",
            done=True,
            created_at=datetime(2026, 2, 3, 11, 0),
        ),
        Entry(
            id=3,
            date="2026-02-03",
            section="plan",
            text="Write tests",
            done=False,
            created_at=datetime(2026, 2, 3, 12, 0),
        ),
    ]


@pytest.mark.asyncio
async def test_entry_list_initialization():
    """Test EntryList initializes correctly."""
    app = EntryListTestApp(section="plan")
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        assert entry_list.section == "plan"
        assert entry_list.entries == []
        assert entry_list.selected_index == 0


@pytest.mark.asyncio
async def test_entry_list_set_entries():
    """Test setting entries in the list."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entries = create_sample_entries()
        entry_list.set_entries(entries)

        assert len(entry_list.entries) == 3
        assert entry_list.entries[0].text == "Fix authentication bug"
        assert entry_list.selected_index == 0


@pytest.mark.asyncio
async def test_entry_list_navigate_down():
    """Test navigating down in the list."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry_list.set_entries(create_sample_entries())

        entry_list.navigate_down()
        assert entry_list.selected_index == 1

        entry_list.navigate_down()
        assert entry_list.selected_index == 2

        # Should not go beyond last item
        entry_list.navigate_down()
        assert entry_list.selected_index == 2


@pytest.mark.asyncio
async def test_entry_list_navigate_up():
    """Test navigating up in the list."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry_list.set_entries(create_sample_entries())

        entry_list.selected_index = 2
        entry_list.navigate_up()
        assert entry_list.selected_index == 1

        entry_list.navigate_up()
        assert entry_list.selected_index == 0

        # Should not go below 0
        entry_list.navigate_up()
        assert entry_list.selected_index == 0


@pytest.mark.asyncio
async def test_entry_list_get_selected_entry():
    """Test getting the selected entry."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entries = create_sample_entries()
        entry_list.set_entries(entries)

        entry_list.selected_index = 1
        selected = entry_list.get_selected_entry()
        assert selected is not None
        assert selected.text == "Review PR #123"
        assert selected.done is True


@pytest.mark.asyncio
async def test_entry_list_get_selected_entry_empty_list():
    """Test getting selected entry when list is empty."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        selected = entry_list.get_selected_entry()
        assert selected is None


@pytest.mark.asyncio
async def test_entry_list_toggle_selected():
    """Test toggling done status of selected entry."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry_list.set_entries(create_sample_entries())

        entry_list.selected_index = 0
        entry_list.toggle_selected()

        assert app.last_action == ("toggle", 1)


@pytest.mark.asyncio
async def test_entry_list_delete_selected():
    """Test deleting selected entry."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry_list.set_entries(create_sample_entries())

        entry_list.selected_index = 1
        entry_list.delete_selected()

        assert app.last_action == ("delete", 2)


@pytest.mark.asyncio
async def test_entry_list_edit_selected():
    """Test editing selected entry."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry_list.set_entries(create_sample_entries())

        entry_list.selected_index = 2
        entry_list.edit_selected()

        assert app.last_action == ("edit", 3)


@pytest.mark.asyncio
async def test_entry_list_reset_selection_when_entries_change():
    """Test selection resets appropriately when entries change."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entries = create_sample_entries()
        entry_list.set_entries(entries)

        # Select last item
        entry_list.selected_index = 2

        # Set fewer entries
        entry_list.set_entries(entries[:2])

        # Selection should be clamped to valid range
        assert entry_list.selected_index == 1


@pytest.mark.asyncio
async def test_move_selected_calls_callback():
    """Test that move_selected triggers the action callback with correct args."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)
        entry = Entry(
            id=42,
            date="2024-01-01",
            section="plan",
            text="Test entry",
            done=False,
            created_at=datetime(2024, 1, 1, 12, 0),
        )
        entry_list.set_entries([entry])

        # Act
        entry_list.move_selected()

        # Assert
        assert app.last_action == ("move", 42)


@pytest.mark.asyncio
async def test_move_selected_no_entries():
    """Test that move_selected with no entries doesn't call callback."""
    app = EntryListTestApp()
    async with app.run_test() as _pilot:
        entry_list = app.query_one(EntryList)

        # Act with empty list
        entry_list.move_selected()

        # Assert - no callback invoked (last_action stays None)
        assert app.last_action is None
