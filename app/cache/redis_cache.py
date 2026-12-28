"""
Redis cache helper with cache-aside strategy and visible hit/miss output.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

from app.patterns.cache_singleton import get_cache_client
from app.config.settings import settings

logger = logging.getLogger(__name__)

DEFAULT_TTL: int = settings.CACHE_TTL

# ANSI colors for terminal output
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
RESET = "\033[0m"
BOLD = "\033[1m"


class RedisCache:
    """Thin wrapper that adds JSON serialisation on top of the Redis client."""

    def __init__(self) -> None:
        self._client_wrapper = get_cache_client()

    @property
    def _client(self):
        return self._client_wrapper.client

    @property
    def available(self) -> bool:
        return self._client_wrapper.is_available

    def get(self, key: str) -> Optional[Any]:
        """Return the cached value or None."""
        if not self.available:
            print(f"  {YELLOW}⚠ CACHE SKIP{RESET}  Redis unavailable — reading from database")
            return None
        try:
            raw = self._client.get(key)
            if raw is not None:
                print(f"  {GREEN}✦ CACHE HIT{RESET}   key={CYAN}{key}{RESET}")
                return json.loads(raw)
            print(f"  {YELLOW}✧ CACHE MISS{RESET}  key={CYAN}{key}{RESET}  → querying database")
            return None
        except Exception as exc:
            print(f"  {RED}✘ CACHE ERROR{RESET} get failed: {exc}")
            return None

    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> bool:
        """Serialise value as JSON and store with a TTL."""
        if not self.available:
            return False
        try:
            self._client.setex(key, ttl, json.dumps(value))
            print(f"  {CYAN}↑ CACHE SET{RESET}   key={CYAN}{key}{RESET}  ttl={ttl}s")
            return True
        except Exception as exc:
            print(f"  {RED}✘ CACHE ERROR{RESET} set failed: {exc}")
            return False

    def delete(self, key: str) -> bool:
        """Remove a single key from the cache."""
        if not self.available:
            return False
        try:
            deleted = self._client.delete(key)
            if deleted:
                print(f"  {RED}✗ CACHE DEL{RESET}   key={CYAN}{key}{RESET}")
            return True
        except Exception as exc:
            print(f"  {RED}✘ CACHE ERROR{RESET} delete failed: {exc}")
            return False

    def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching a glob pattern."""
        if not self.available:
            return 0
        try:
            keys = self._client.keys(pattern)
            if keys:
                count = self._client.delete(*keys)
                print(f"  {RED}✗ CACHE DEL{RESET}   pattern={CYAN}{pattern}{RESET}  ({count} keys removed)")
                return count
            return 0
        except Exception as exc:
            print(f"  {RED}✘ CACHE ERROR{RESET} delete_pattern failed: {exc}")
            return 0

    def clear_all(self) -> bool:
        """Flush the entire Redis database."""
        if not self.available:
            return False
        try:
            self._client.flushdb()
            print(f"  {RED}{BOLD}✗ CACHE FLUSHED{RESET}  All keys removed")
            return True
        except Exception as exc:
            print(f"  {RED}✘ CACHE ERROR{RESET} clear failed: {exc}")
            return False

    @staticmethod
    def key_media_detail(media_id: int) -> str:
        return f"media:detail:{media_id}"

    @staticmethod
    def key_media_all() -> str:
        return "media:all"

    @staticmethod
    def key_avg_rating(media_id: int) -> str:
        return f"media:avg_rating:{media_id}"

    @staticmethod
    def key_top_rated() -> str:
        return "media:top_rated"

    @staticmethod
    def key_trending() -> str:
        return "media:trending"

    @staticmethod
    def key_recommendations(user_id: int) -> str:
        return f"user:recommendations:{user_id}"