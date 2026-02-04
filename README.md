# wdyd (What Did You Do)

A modern TUI (Terminal User Interface) application for tracking daily work plans and blockers, built with Python and Textual.

![wdyd screenshot](docs/images/screenshot.png)

## Features

- **Daily Standup Tracking**: Track your daily plans and blockers in a clean, terminal-based interface
- **Week Navigation**: Browse past days with arrow keys, jump back to today with `t`
- **Visual Entry Indicators**: See at a glance which days have entries (● filled, ○ empty)
- **Quick Command Palette**: Fast entry creation via command-line style input (`/plan`, `/blocker`)
- **Keyboard-First Design**: Everything accessible via keyboard shortcuts—no mouse needed
- **Entry Management**:
  - Toggle items as done with `x`
  - Delete entries with `d`
  - Move items between plans and blockers with `m`
  - Clear entire sections with `/clear`
- **SQLite Storage**: All data stored locally in SQLite database
- **Past Day Viewing**: Review historical entries (editing restricted to today)

## Installation

### Via Homebrew (recommended)

The easiest way to install `wdyd` is through Homebrew:

```bash
# Add the tap
brew tap faizmokh/tap

# Install wdyd
brew install wdyd

# Run the app
wdyd
```

**Updating:**

```bash
brew upgrade wdyd
```

**Uninstalling:**

```bash
brew uninstall wdyd
brew untap faizmokh/tap
```

**Data location:** Your data is stored in `~/.local/share/wdyd/wdyd.db`

### Via pip

```bash
pip install wdyd
```

### From source

```bash
git clone https://github.com/faizmokh/wdyd
cd wdyd
uv sync --all-extras
```

## Usage

Launch the application:

```bash
wdyd
```

### Keyboard Shortcuts

#### Navigation

| Key | Action |
|-----|--------|
| `←` / `→` | Previous / Next day |
| `↑` / `↓` | Navigate up / down in list |
| `Tab` | Switch between Plan & Blockers sections |
| `t` | Jump to today |
| `?` | Show help screen |

#### Entry Actions

| Key | Action |
|-----|--------|
| `x` | Toggle done status |
| `d` | Delete selected entry |
| `m` | Move to other section (plan ↔ blocker) |

#### Other

| Key | Action |
|-----|--------|
| `Ctrl+C` | Quit application |

### Command Palette

Type commands at the bottom input:

| Command | Description |
|---------|-------------|
| `/plan <text>` | Add plan item |
| `/blocker <text>` | Add blocker item |
| `/rm <n>` | Delete item #n |
| `/clear plan` \| `/clear blocker` | Clear all items in section |
| `/quit` or `/q` | Exit application |

## Development Setup

### Prerequisites

- Python >= 3.11
- [uv](https://github.com/astral-sh/uv) package manager

### Install Dependencies

```bash
# Install all dependencies including dev tools
uv sync --extra dev

# Install pre-commit hooks
uv run pre-commit install
uv run pre-commit install --hook-type pre-push
```

### Development Commands

```bash
# Run the app
uv run wdyd

# Run tests
uv run pytest

# Run tests with coverage report
uv run pytest --cov --cov-report=html

# Type check
uv run mypy src/

# Lint and format
uv run ruff check src/ tests/
uv run ruff format src/ tests/

# Run all quality checks (pre-commit)
uv run pre-commit run --all-files
```

## Code Style

- **Formatter**: Ruff (88 char line length, Black-compatible)
- **Linter**: Ruff (async-aware, security checks, type annotation enforcement)
- **Type Checker**: mypy (strict mode)
- **Docstrings**: Google style
- **Testing**: pytest with 80% minimum coverage
- **Pre-commit**: Automated checks prevent common issues

### Guidelines

- All public functions must have type annotations and docstrings
- Prefer async functions for Textual lifecycle methods
- Use pathlib for file operations
- Document Widget keybindings and reactive attributes
- Minimum 80% test coverage required

### Example Widget Documentation

```python
from typing import Literal
from textual.widgets import Widget
from textual.reactive import reactive

class EntryList(Widget):
    """Display and manage plan/blocker entries for a specific section.

    Shows entries for the current date, allowing keyboard navigation
    and status toggling. Supports inline editing and deletion.

    Attributes:
        section: Section type ('plan' or 'blocker').
        selected_index: Currently selected entry index (reactive).
        entries: List of entries to display (reactive).

    Keybindings:
        up/down: Navigate entries
        x: Toggle completion status
        d: Delete selected entry
        enter: Edit entry inline
    """

    section: Literal["plan", "blocker"]
    selected_index: reactive[int] = reactive(0)
    entries: reactive[list[Entry]] = reactive([])
```

### Example Function Documentation

```python
def add_entry(self, entry: Entry) -> int:
    """Add a new entry to the database.

    Args:
        entry: The entry to add.

    Returns:
        The ID of the newly created entry.

    Raises:
        sqlite3.Error: If database operation fails.
    """
```

## Testing

The project uses pytest with async support for testing Textual widgets:

```bash
# Run all tests
uv run pytest

# Run specific test file
uv run pytest tests/unit/test_db.py

# Run with coverage
uv run pytest --cov --cov-report=html

# Run only fast tests (skip slow/integration)
uv run pytest -m "not slow and not integration"
```

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── unit/                    # Unit tests
│   ├── test_db.py          # Database operations
│   ├── test_models.py      # Data models
│   └── test_commands.py    # Command parsing
├── integration/             # Integration tests
│   ├── test_app.py         # Full app integration
│   └── test_workflows.py   # User workflows
└── widgets/                 # Widget tests
    ├── test_week_bar.py
    ├── test_entry_list.py
    └── test_command_input.py
```

## Architecture

### Project Structure

```
src/wdyd/           # Main application code
  __init__.py       # Package initialization
  __main__.py       # Entry point
  app.py            # Main Textual app
  db.py             # Database operations
  models.py         # Data models
  widgets/          # UI widgets
    command_input.py    # Command palette
    entry_list.py       # Entry list widget
    help_screen.py      # Help overlay
    section_header.py   # Section headers
    week_bar.py         # Date navigation

tests/              # Test suite
  conftest.py       # Shared fixtures
  unit/             # Unit tests
  integration/      # Integration tests
  widgets/          # Textual widget tests
```

### Tech Stack

- **Python**: >= 3.11
- **UI Framework**: Textual >= 0.50.0
- **Database**: SQLite (via stdlib)
- **Package Manager**: uv
- **Testing**: pytest with async support

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
