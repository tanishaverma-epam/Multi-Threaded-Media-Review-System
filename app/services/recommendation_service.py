"""
Business logic for the recommendation engine.

ALGORITHM OVERVIEW:
    1. Use GenreBasedStrategy to find media in genres the user rates highly (>= 6)
       that the user hasn't reviewed yet.
    2. Fall back to HighlyRatedStrategy when the user has no strong genre
       preferences (new users, for example).
    3. Merge results, remove duplicates, and return up to `limit` items.

The service uses the Strategy Pattern so the algorithm is easily swappable
or extendable. Recommendation results are cached per user.
"""

import logging
from typing import Any

from app.database.connection import get_session
from app.database.models import Media
from app.patterns.recommendation_strategy import (
    GenreBasedStrategy,
    HighlyRatedStrategy,
    TrendingStrategy,
    RecommendationStrategy,
)
from app.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


def _media_to_dict(media: Media) -> dict[str, Any]:
    return {
        "id": media.id,
        "title": media.title,
        "media_type": media.media_type,
        "genre": media.genre,
        "description": media.description,
        "release_year": media.release_year,
    }


class RecommendationService:
    """Generates media recommendations for a user."""

    def __init__(self) -> None:
        self.cache = RedisCache()
        # Default strategies in priority order
        self.strategies: list[RecommendationStrategy] = [
            GenreBasedStrategy(),
            HighlyRatedStrategy(),
        ]

    def set_strategies(self, strategies: list[RecommendationStrategy]) -> None:
        """Replace the recommendation strategy list at runtime."""
        self.strategies = strategies

    def get_recommendations(
        self, user_id: int, limit: int = 5
    ) -> list[Media]:
        """
        Return up to `limit` recommended media items for the given user.
        Results are cached so repeated calls are fast.
        """
        cache_key = RedisCache.key_recommendations(user_id)
        cached = self.cache.get(cache_key)
        if cached is not None:
            results = []
            for d in cached:
                m = Media(
                    title=d["title"],
                    media_type=d["media_type"],
                    genre=d["genre"],
                    description=d.get("description"),
                    release_year=d.get("release_year"),
                )
                m.id = d["id"]
                results.append(m)
            return results[:limit]

        session = get_session()
        try:
            seen_ids: set[int] = set()
            combined: list[Media] = []

            for strategy in self.strategies:
                items = strategy.recommend(session, user_id, limit=limit)
                for item in items:
                    if item.id not in seen_ids:
                        seen_ids.add(item.id)
                        combined.append(item)
                    if len(combined) >= limit:
                        break
                if len(combined) >= limit:
                    break

            combined = combined[:limit]
            self.cache.set(
                cache_key, [_media_to_dict(m) for m in combined]
            )
            logger.info(
                "Generated %d recommendations for user %d", len(combined), user_id
            )
            return combined
        finally:
            session.close()

    def get_trending(self, limit: int = 5) -> list[dict[str, Any]]:
        """
        Return trending media — those with the most reviews and decent ratings.
        """
        cache_key = RedisCache.key_trending()
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached[:limit]

        from app.repositories.review_repository import ReviewRepository
        from app.repositories.media_repository import MediaRepository

        review_repo = ReviewRepository()
        media_repo = MediaRepository()

        session = get_session()
        try:
            stats = review_repo.average_ratings_all_media(session)
            results = []
            for media_id, avg_rating, review_count in stats:
                media = media_repo.get_by_id(session, media_id)
                if media:
                    results.append({
                        "id": media.id,
                        "title": media.title,
                        "media_type": media.media_type,
                        "genre": media.genre,
                        "avg_rating": round(float(avg_rating), 2),
                        "review_count": int(review_count),
                    })
            # Sort by review_count desc, then avg_rating desc
            results.sort(key=lambda x: (-x["review_count"], -x["avg_rating"]))
            self.cache.set(cache_key, results)
            return results[:limit]
        finally:
            session.close()