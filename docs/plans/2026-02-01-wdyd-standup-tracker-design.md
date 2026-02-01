# wdyd - Personal Standup Tracker

A TUI app built with Textual for tracking daily standup updates.

## Overview

**wdyd** (what did you do) is a personal standup tracker that lives in your terminal. It shows the current week as a horizontal timeline, with today's entry always visible and editable.

**Use case:** Personal tracking to stay organized throughout the day. Not designed for team sharing.

## Core Features

### Two sections per day
- **Plan** - Bullet items for what you intend to work on
- **Blockers** - Bullet items for anything impeding progress

### Weekly history
- View the current week (Mon-Fri)
- Navigate between days to see past entries (read-only)
- Edit only today's entries

### Quick input via command palette
- `/plan Fix the login bug` - Adds item to today's plan
- `/blocker Waiting on API access` - Adds item to today's blockers
- `/done 2` - Marks plan item #2 as complete

## UI Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  wdyd                                          Mon, Feb 3 2026  │
├─────────────────────────────────────────────────────────────────┤
│  ◀ Mon   Tue   Wed   Thu   Fri ▶                               │
│    ●     ●     ○     ○     ○                                   │
├─────────────────────────────────────────────────────────────────┤
│  PLAN                                                           │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 1. ✓ Fix the login bug                                     │ │
│  │ 2.   Review PR #42                                         │ │
│  │ 3.   Write tests for auth module                           │ │
│  └────────────────────────────────────────────────────────────┘ │
│  BLOCKERS                                                       │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ 1.   Waiting on design specs                               │ │
│  └────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│  > /plan _                                                      │
└─────────────────────────────────────────────────────────────────┘
```

**Key elements:**
- Week bar at top with dots (● = has entries, ○ = empty)
- Today highlighted, left/right arrows to navigate days
- Command input always visible at bottom
- Past days viewable but command input disabled for them

## Commands & Hotkeys

### Command palette (for today only)

| Command | Action |
|---------|--------|
| `/plan <text>` | Add item to Plan |
| `/blocker <text>` | Add item to Blockers |
| `/rm <n>` | Delete selected item or item #n |
| `/clear plan` | Clear all plan items |
| `/clear blockers` | Clear all blockers |
| `/quit` or `/q` | Exit app |

### Hotkeys (when item selected)

| Key | Action |
|-----|--------|
| `↑/↓` | Navigate items in current list |
| `Tab` | Switch between Plan/Blockers |
| `←/→` | Navigate between days |
| `Enter` or `e` | Edit item inline |
| `x` | Toggle done |
| `m` | Move to other section |
| `d` | Delete item |
| `?` | Show help overlay |

### Global

| Key | Action |
|-----|--------|
| `Ctrl+C` | Quit |
| `t` | Jump to today |

## Data Storage

SQLite database stored at `~/.wdyd/wdyd.db` for future indexing and brag document queries.

### Schema

```sql
CREATE TABLE entries (
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,
    section TEXT NOT NULL,  -- 'plan' or 'blocker'
    text TEXT NOT NULL,
    done BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_date ON entries(date);
CREATE INDEX idx_section ON entries(date, section);
```

### Future brag doc queries

```sql
-- All completed items from January
SELECT * FROM entries
WHERE done = TRUE AND date LIKE '2026-01%';

-- Search for keyword
SELECT * FROM entries WHERE text LIKE '%shipped%';
```

## Project Structure

```
wdyd/
├── pyproject.toml
├── uv.lock
├── src/
│   └── wdyd/
│       ├── __init__.py
│       ├── __main__.py     # Entry point
│       ├── app.py          # Main Textual App class
│       ├── db.py           # SQLite operations
│       ├── models.py       # Entry dataclass
│       └── widgets/
│           ├── __init__.py
│           ├── week_bar.py     # Week navigation strip
│           ├── entry_list.py   # Plan/Blocker list widget
│           └── command_input.py # Command palette input
└── tests/
    ├── test_db.py
    └── test_commands.py
```

## Dependencies

Managed with `uv`:

- `textual>=0.50.0` - TUI framework
- `sqlite3` - Built into Python

### Commands

| Action | Command |
|--------|---------|
| Init project | `uv init` |
| Add dependency | `uv add textual` |
| Run app | `uv run wdyd` |
| Run tests | `uv run pytest` |
| Install globally | `uv tool install .` |

## pyproject.toml

```toml
[project]
name = "wdyd"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["textual>=0.50.0"]

[project.scripts]
wdyd = "wdyd.__main__:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```
