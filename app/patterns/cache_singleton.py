"""
Singleton Pattern — Cache Client.
"""

from __future__ import annotations

import logging
from typing import Optional

import redis

from app.config.settings import settings

logger = logging.getLogger(__name__)

GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"
BOLD = "\033[1m"


class CacheClient:
    """Singleton wrapper around the Redis client."""

    _instance: Optional[CacheClient] = None
    _initialised: bool = False

    def __new__(cls) -> CacheClient:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if self._initialised:
            return
        self._initialised = True
        self.client: Optional[redis.Redis] = None
        self._connect()

    def _connect(self) -> None:
        """Try to connect to Redis."""
        try:
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            self.client.ping()
            print(f"\n  {GREEN}{BOLD}✔ REDIS CONNECTED{RESET}  "
                  f"{CYAN}{settings.REDIS_HOST}:{settings.REDIS_PORT}{RESET} (db={settings.REDIS_DB})")
            print(f"  {GREEN}  Cache enabled{RESET} — TTL: {settings.CACHE_TTL}s\n")
        except (redis.ConnectionError, redis.TimeoutError, OSError) as exc:
            self.client = None
            print(f"\n  {YELLOW}{BOLD}⚠ REDIS UNAVAILABLE{RESET}{exc}")
            print(f"  {YELLOW}  Running without cache — all reads go to SQLite{RESET}\n")

    @property
    def is_available(self) -> bool:
        """Check if Redis is reachable."""
        if self.client is None:
            return False
        try:
            self.client.ping()
            return True
        except (redis.ConnectionError, redis.TimeoutError, OSError):
            self.client = None
            return False

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton (for tests)."""
        cls._instance = None
        cls._initialised = False


def get_cache_client() -> CacheClient:
    """Return the singleton CacheClient instance."""
    return CacheClient()