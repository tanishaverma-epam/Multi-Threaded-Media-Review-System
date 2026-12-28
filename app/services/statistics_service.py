"""
Business logic for media statistics.

Uses multithreading to compute statistics for multiple media items
concurrently — a practical example of ThreadPoolExecutor.
"""

import logging
from typing import Any

from app.database.connection import get_session
from app.repositories.media_repository import MediaRepository
from app.repositories.review_repository import ReviewRepository
from app.cache.redis_cache import RedisCache
from app.concurrency.task_executor import TaskExecutor

logger = logging.getLogger(__name__)


class StatisticsService:
    """Compute and return aggregated media statistics."""

    def __init__(self) -> None:
        self.media_repo = MediaRepository()
        self.review_repo = ReviewRepository()
        self.cache = RedisCache()
        self.executor = TaskExecutor()

    def _compute_single_media_stats(self, media_id: int) -> dict[str, Any] | None:
        """
        Fetch stats for one media item.
        Uses its OWN session — safe for use in a thread.
        """
        session = get_session()
        try:
            media = self.media_repo.get_by_id(session, media_id)
            if media is None:
                return None
            avg = self.review_repo.average_rating_for_media(session, media_id)
            count = self.review_repo.review_count_for_media(session, media_id)
            return {
                "id": media.id,
                "title": media.title,
                "media_type": media.media_type,
                "genre": media.genre,
                "avg_rating": avg,
                "review_count": count,
            }
        finally:
            session.close()

    def get_all_media_stats(self) -> list[dict[str, Any]]:
        """
        Compute stats for every media item — concurrently.
        Each media item is processed in its own thread with its own DB session.
        """
        session = get_session()
        try:
            media_ids = self.media_repo.get_ids(session)
        finally:
            session.close()

        if not media_ids:
            return []

        results = self.executor.run_tasks_for_items(
            media_ids, self._compute_single_media_stats
        )
        # Filter out None results and sort by avg_rating desc
        stats = [r for r in results if r is not None]
        stats.sort(key=lambda x: (x["avg_rating"] or 0), reverse=True)
        return stats

    def get_top_rated(self, limit: int = 5) -> list[dict[str, Any]]:
        """Return the highest-rated media items (cached)."""
        cache_key = RedisCache.key_top_rated()
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached[:limit]

        all_stats = self.get_all_media_stats()
        # Only include items that have been reviewed
        rated = [s for s in all_stats if s["avg_rating"] is not None]
        rated.sort(key=lambda x: -x["avg_rating"])
        top = rated[:limit]
        self.cache.set(cache_key, rated)
        return top

    def get_lowest_rated(self, limit: int = 5) -> list[dict[str, Any]]:
        """Return the lowest-rated media items."""
        all_stats = self.get_all_media_stats()
        rated = [s for s in all_stats if s["avg_rating"] is not None]
        rated.sort(key=lambda x: x["avg_rating"])
        return rated[:limit]