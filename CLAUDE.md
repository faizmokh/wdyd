# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

wdyd (What Did You Do) is a TUI (Terminal User Interface) application for tracking daily work plans and blockers, built with Python and Textual.

## Development Setup

All development tools are configured through `pyproject.toml` and managed via `uv`.

### Quick Start

```bash
# Install dependencies
uv sync --all-extras

# Install pre-commit hooks
uv run pre-commit install
uv run pre-commit install --hook-type pre-push
```

## Development Commands

```bash
# Run the app
uv run wdyd

# Run tests
uv run pytest

# Type check
uv run mypy src/

# Lint and format
uv run ruff check src/ tests/
uv run ruff format src/ tests/

# Run all quality checks
uv run pre-commit run --all-files
```

## Code Style and Standards

- **Formatter**: Ruff (88 char line length, Black-compatible)
- **Linter**: Ruff with strict rules including async checks
- **Type Checker**: mypy in strict mode
- **Docstrings**: Google style (required for all public APIs)
- **Testing**: pytest with 80% minimum coverage
- **Pre-commit**: Automated quality checks before commits

### Key Guidelines

1. **Type Annotations**: All public functions MUST have complete type annotations
2. **Docstrings**: All public modules, classes, and functions MUST have Google-style docstrings
3. **Testing**: 80% minimum coverage; all new features require tests
4. **Async**: Use `async def` for all Textual lifecycle methods
5. **Imports**: Follow Ruff's isort ordering (stdlib, third-party, local)
6. **Error Handling**: Document exceptions in docstrings, use type hints for Optional returns

## Architecture

### Project Structure

```
src/wdyd/           # Main application code
  __init__.py       # Package initialization
  __main__.py       # Entry point
  db.py             # Database operations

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

## Pre-commit Hooks

Automated checks run on every commit:
- Ruff formatting and linting
- mypy type checking
- Secret detection (gitleaks)
- Standard file checks (YAML, JSON, TOML)

Tests run on push (not every commit) to keep workflow fast.

## CI/CD

GitHub Actions CI runs on all PRs and pushes to main/develop:
- Multi-version testing (Python 3.11, 3.12)
- Full pre-commit check suite
- Test coverage reporting
- Type checking with mypy
