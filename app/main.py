"""
Application bootstrap.
Initialises database, configures logging, parses CLI arguments.
"""

import logging
from app.config.settings import configure_logging
from app.database.connection import init_db

logger = logging.getLogger(__name__)


def main() -> None:
    """Entry point: set up everything and execute the CLI command."""
    configure_logging()
    init_db()

    from app.cli import run_cli
    run_cli()


if __name__ == "__main__":
    main()