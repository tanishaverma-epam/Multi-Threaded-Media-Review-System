"""
Application bootstrap.

Initialises the database, configures logging, and launches the CLI.
"""

import logging
from app.config.settings import configure_logging
from app.database.connection import init_db

logger = logging.getLogger(__name__)


def main() -> None:
    """Entry point: set up everything and start the interactive CLI."""
    configure_logging()
    logger.info("Starting Media Review System...")
    init_db()

    # Import CLI here to avoid circular imports during setup
    from app.cli import run_cli
    run_cli()


if __name__ == "__main__":
    main()