# wdyd (What Did You Do)

A modern TUI (Terminal User Interface) application for tracking daily work plans and blockers, built with Python and Textual.

## Features

*Coming soon*

## Installation

### Via Homebrew (recommended)

```bash
brew tap faizmokh/tap
brew install wdyd
```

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

```bash
# Run the application
uv run wdyd
```

## Development Setup

### Prerequisites

- Python >= 3.11
- [uv](https://github.com/astral-sh/uv) package manager

### Install Dependencies

```bash
# Install all dependencies including dev tools
uv sync --dev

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

*To be documented as the codebase grows.*

## License

*To be determined*

## Contributing

*To be determined*
