"""
Tests for the caching layer.

These tests verify:
  - Cache hit / cache miss behaviour
  - Graceful fallback when Redis is unavailable
"""

import pytest
from unittest.mock import patch, MagicMock
from app.cache.redis_cache import RedisCache
from app.patterns.cache_singleton import CacheClient


class TestRedisCacheWithMock:
    """Test cache operations using a mocked Redis client."""

    def setup_method(self):
        """Reset singleton and create a cache with mocked client."""
        CacheClient.reset()

    def test_cache_set_and_get_hit(self):
        """Simulate a cache hit scenario."""
        cache = RedisCache()
        # Mock the client wrapper
        mock_client = MagicMock()
        cache._client_wrapper.client = mock_client
        mock_client.ping.return_value = True

        # Simulate set
        mock_client.setex.return_value = True
        result = cache.set("test:key", {"title": "Inception"})
        assert result is True

        # Simulate get (cache hit)
        import json
        mock_client.get.return_value = json.dumps({"title": "Inception"})
        value = cache.get("test:key")
        assert value == {"title": "Inception"}

    def test_cache_miss(self):
        """When a key doesn't exist, get() returns None."""
        cache = RedisCache()
        mock_client = MagicMock()
        cache._client_wrapper.client = mock_client
        mock_client.ping.return_value = True
        mock_client.get.return_value = None

        value = cache.get("nonexistent:key")
        assert value is None

    def test_cache_delete(self):
        """Deleting a key should call Redis delete."""
        cache = RedisCache()
        mock_client = MagicMock()
        cache._client_wrapper.client = mock_client
        mock_client.ping.return_value = True
        mock_client.delete.return_value = 1

        result = cache.delete("test:key")
        assert result is True
        mock_client.delete.assert_called_once_with("test:key")


class TestRedisFallback:
    """Test graceful degradation when Redis is unavailable."""

    def setup_method(self):
        CacheClient.reset()

    def test_get_returns_none_when_unavailable(self):
        """When Redis is down, get() should return None gracefully."""
        cache = RedisCache()
        cache._client_wrapper.client = None  # Simulate Redis being down
        value = cache.get("any:key")
        assert value is None

    def test_set_returns_false_when_unavailable(self):
        """When Redis is down, set() should return False."""
        cache = RedisCache()
        cache._client_wrapper.client = None
        result = cache.set("any:key", "value")
        assert result is False

    def test_delete_returns_false_when_unavailable(self):
        """When Redis is down, delete() should return False."""
        cache = RedisCache()
        cache._client_wrapper.client = None
        result = cache.delete("any:key")
        assert result is False

    def test_clear_all_returns_false_when_unavailable(self):
        """When Redis is down, clear_all() should return False."""
        cache = RedisCache()
        cache._client_wrapper.client = None
        result = cache.clear_all()
        assert result is False

    def teardown_method(self):
        CacheClient.reset()