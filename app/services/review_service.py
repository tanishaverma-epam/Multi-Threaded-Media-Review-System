"""
Business logic for review management.
"""

import logging
from typing import Optional

from sqlalchemy.exc import IntegrityError

from app.database.connection import get_session
from app.database.models import Review
from app.repositories.review_repository import ReviewRepository
from app.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


class ReviewService:
    """Handles creating, reading, updating, and deleting reviews."""

    def __init__(self) -> None:
        self.repo = ReviewRepository()
        self.cache = RedisCache()

    def _invalidate_media_caches(self, media_id: int) -> None:
        """Remove cached data that depends on reviews for a media item."""
        self.cache.delete(RedisCache.key_avg_rating(media_id))
        self.cache.delete(RedisCache.key_top_rated())
        self.cache.delete(RedisCache.key_trending())
        self.cache.delete_pattern("user:recommendations:*")

    def add_review(
        self,
        user_id: int,
        media_id: int,
        rating: float,
        review_text: str = "",
    ) -> tuple[bool, str, Optional[Review]]:
        """Submit a new review."""
        # Validate rating range
        if not (1 <= rating <= 10):
            return False, "Rating must be between 1 and 10.", None

        session = get_session()
        try:
            # Check for duplicate
            existing = self.repo.get_by_user_and_media(session, user_id, media_id)
            if existing:
                return (
                    False,
                    "You have already reviewed this media item. Use update instead.",
                    None,
                )

            review = Review(
                user_id=user_id,
                media_id=media_id,
                rating=rating,
                review_text=review_text.strip() if review_text else None,
            )
            review = self.repo.create(session, review)
            self._invalidate_media_caches(media_id)
            logger.info(
                "Review added: user=%d media=%d rating=%.1f",
                user_id, media_id, rating,
            )
            return True, "Review submitted successfully!", review
        except IntegrityError:
            session.rollback()
            return False, "Duplicate review or invalid reference.", None
        except Exception as exc:
            session.rollback()
            logger.error("Add review failed: %s", exc)
            return False, f"Failed to add review: {exc}", None
        finally:
            session.close()

    def update_review(
        self,
        review_id: int,
        user_id: int,
        rating: Optional[float] = None,
        review_text: Optional[str] = None,
    ) -> tuple[bool, str]:
        """Update an existing review (only the author may update)."""
        if rating is not None and not (1 <= rating <= 10):
            return False, "Rating must be between 1 and 10."

        session = get_session()
        try:
            review = self.repo.get_by_id(session, review_id)
            if review is None:
                return False, "Review not found."
            if review.user_id != user_id:
                return False, "You can only update your own reviews."
            self.repo.update(session, review, rating=rating, review_text=review_text)
            self._invalidate_media_caches(review.media_id)
            return True, "Review updated successfully!"
        except Exception as exc:
            session.rollback()
            logger.error("Update review failed: %s", exc)
            return False, f"Failed to update review: {exc}"
        finally:
            session.close()

    def delete_review(self, review_id: int, user_id: int) -> tuple[bool, str]:
        """Delete a review (only the author may delete)."""
        session = get_session()
        try:
            review = self.repo.get_by_id(session, review_id)
            if review is None:
                return False, "Review not found."
            if review.user_id != user_id:
                return False, "You can only delete your own reviews."
            media_id = review.media_id
            self.repo.delete(session, review)
            self._invalidate_media_caches(media_id)
            return True, "Review deleted successfully!"
        except Exception as exc:
            session.rollback()
            logger.error("Delete review failed: %s", exc)
            return False, f"Failed to delete review: {exc}"
        finally:
            session.close()

    def get_reviews_for_media(self, media_id: int) -> list[Review]:
        session = get_session()
        try:
            return self.repo.get_reviews_for_media(session, media_id)
        finally:
            session.close()

    def get_average_rating(self, media_id: int) -> Optional[float]:
        """Get average rating (cached)."""
        cache_key = RedisCache.key_avg_rating(media_id)
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached

        session = get_session()
        try:
            avg = self.repo.average_rating_for_media(session, media_id)
            if avg is not None:
                self.cache.set(cache_key, avg)
            return avg
        finally:
            session.close()

    def get_review_count(self, media_id: int) -> int:
        session = get_session()
        try:
            return self.repo.review_count_for_media(session, media_id)
        finally:
            session.close()

    def get_reviews_by_user(self, user_id: int) -> list[Review]:
        """Return every review written by the given user."""
        session = get_session()
        try:
            return self.repo.get_reviews_by_user(session, user_id)
        finally:
            session.close()

    def get_reviews_by_user(self, user_id: int) -> list[Review]:
        """Return every review written by the given user."""
        session = get_session()
        try:
            return self.repo.get_reviews_by_user(session, user_id)
        finally:
            session.close()