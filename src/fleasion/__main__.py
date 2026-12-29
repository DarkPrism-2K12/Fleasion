"""DarkPrism application entry point."""

# ruff: file-ignore[import-outside-top-level]

from __future__ import annotations

import sys

lazy from fleasion.startup_errors import report_blocked_startup


def main() -> None:
    """Start the non-intercepting DarkPrism desktop application."""
    try:
        from fleasion.app.darkprism import run_darkprism_application
    except (ImportError, OSError) as exc:
        if not report_blocked_startup(exc):
            raise
        sys.exit(1)

    run_darkprism_application()


if __name__ == "__main__":
    main()
