"""Main entry point for the wdyd application."""

from pathlib import Path

from wdyd.app import WdydApp


def main() -> None:
    """Run the wdyd TUI application.

    This is the main entry point that will launch the Textual app.
    """
    # Ensure ~/.wdyd directory exists
    data_dir = Path.home() / ".wdyd"
    data_dir.mkdir(parents=True, exist_ok=True)

    # Initialize and run the app
    db_path = data_dir / "wdyd.db"
    app = WdydApp(db_path=db_path)
    app.run()


if __name__ == "__main__":
    main()
