"""Data models for wdyd application."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Entry:
    """Represents a work entry (plan or blocker item).

    Attributes:
        id: Unique identifier for the entry.
        date: Date in ISO format (YYYY-MM-DD).
        section: Section type ('plan' or 'blocker').
        text: Entry text content.
        done: Whether the entry is marked as done.
        created_at: Timestamp when the entry was created.
    """

    id: int
    date: str
    section: str
    text: str
    done: bool
    created_at: datetime
