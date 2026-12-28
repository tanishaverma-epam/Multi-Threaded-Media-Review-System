"""
Application settings and configuration.

Loads configuration from environment variables or .env file.
Provides sensible defaults so the application works out of the box.
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if it exists
_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=_env_path)


class Settings:
    """
    Central configuration for the entire application.

    All settings are read from environment variables with fallback defaults.
    This means you can run the app without any .env file — it will just
    use SQLite in the project root and try localhost Redis.
    """

    # ── Database ──────────────────────────────────────────────────────
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///media_review.db",
    )

    # ── Redis ─────────────────────────────────────────────────────────
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))

    # ── Caching ───────────────────────────────────────────────────────
    CACHE_TTL: int = int(os.getenv("CACHE_TTL", "300"))  # seconds

    # ── Logging ───────────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # ── Concurrency ──────────────────────────────────────────────────
    MAX_WORKERS: int = int(os.getenv("MAX_WORKERS", "4"))


settings = Settings()


def configure_logging() -> None:
    """Set up application-wide logging."""
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )