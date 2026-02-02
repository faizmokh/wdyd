"""Section header widget for labeling Plan and Blockers sections."""

from textual.widgets import Static


class SectionHeader(Static):
    """Header label for Plan or Blockers section.

    Displays a styled section title with optional count.

    Attributes:
        section: Section type ('plan' or 'blocker').
        count: Number of entries in the section.
    """

    def __init__(
        self,
        section: str,
        count: int = 0,
        name: str | None = None,
        id: str | None = None,
    ) -> None:
        """Initialize section header widget.

        Args:
            section: Section type ('plan' or 'blocker').
            count: Number of entries in the section.
            name: Optional widget name.
            id: Optional widget ID.
        """
        # Capitalize section for display
        display_name = section.capitalize()
        super().__init__(f"{display_name} ({count})", name=name, id=id)
        self.section = section
        self.count = count

    def update_count(self, count: int) -> None:
        """Update the entry count display.

        Args:
            count: New entry count.
        """
        self.count = count
        display_name = self.section.capitalize()
        self.update(f"{display_name} ({count})")
