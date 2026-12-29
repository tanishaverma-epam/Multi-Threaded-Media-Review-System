"""
Business logic for review management.

Concurrency notes:
  * Every method opens its own SQLAlchemy session and closes it again, so
    sessions are never shared between threads.
  * The UNIQUE(user_id, media_id) constraint is the final guard against
    duplicate reviews. The "already reviewed?" check is a friendly early
    exit, but two simultaneous requests can both pass it. The database
    rejects the second insert and we report it as a duplicate.
"""

import logging
from typing import Optional

from sqlalchemy.exc import IntegrityError, OperationalError

from app.cache.redis_cache import RedisCache
from app.concurrency.task_executor import TaskExecutor
from app.database.connection import get_session
from app.database.models import Review
from app.repositories.media_repository import MediaRepository
from app.repositories.review_repository import ReviewRepository

logger = logging.getLogger(__name__)

ReviewResult = tuple[bool, str, Optional[Review]]


class ReviewService:
    """Handles creating, reading, updating, and deleting reviews."""

    def __init__(self) -> None:
        self.repo = ReviewRepository()
        self.media_repo = MediaRepository()
        self.cache = RedisCache()
        self.executor = TaskExecutor()

    # ── Cache helpers ─────────────────────────────────────────────────

    def _invalidate_media_caches(self, media_id: int) -> None:
        """Remove cached data that depends on reviews for a media item."""
        self.cache.delete(RedisCache.key_avg_rating(media_id))
        self.cache.delete(RedisCache.key_top_rated())
        self.cache.delete(RedisCache.key_trending())
        self.cache.delete_pattern("user:recommendations:*")

    # ── Create ────────────────────────────────────────────────────────

    def _insert_review(
        self, user_id: int, media_id: int, rating: float, review_text: str
    ) -> ReviewResult:
        """
        Validate and insert one review. Does NOT touch the cache, so it is
        safe to call from many threads and lets callers batch invalidation.
        """
        if not (1 <= rating <= 10):
            return False, "Rating must be between 1 and 10.", None

        session = get_session()
        try:
            if self.media_repo.get_by_id(session, media_id) is None:
                return False, f"Media with ID {media_id} not found.", None

            if self.repo.get_by_user_and_media(session, user_id, media_id):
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
            logger.info(
                "Review added: user=%d media=%d rating=%.1f",
                user_id, media_id, rating,
            )
            return True, "Review submitted successfully!", review
        except IntegrityError:
            # Another request inserted the same (user, media) pair first.
            session.rollback()
            return (
                False,
                "You have already reviewed this media item. Use update instead.",
                None,
            )
        except OperationalError as exc:
            session.rollback()
            logger.error("Database busy or unavailable: %s", exc)
            return False, "The database is busy. Please try again.", None
        except Exception as exc:
            session.rollback()
            logger.error("Add review failed: %s", exc)
            return False, f"Failed to add review: {exc}", None
        finally:
            session.close()

    def add_review(
        self,
        user_id: int,
        media_id: int,
        rating: float,
        review_text: str = "",
    ) -> ReviewResult:
        """Submit one review and invalidate the affected cache entries."""
        result = self._insert_review(user_id, media_id, rating, review_text)
        if result[0]:
            self._invalidate_media_caches(media_id)
        return result

    def bulk_add_reviews(
        self,
        user_id: int,
        entries: list[tuple[int, float, str]],
    ) -> list[tuple[bool, str]]:
        """
        Submit many reviews concurrently using a thread pool.

        Args:
            user_id: The reviewing user.
            entries: (media_id, rating, review_text) tuples.

        Returns:
            One (success, message) per entry, in the same order as `entries`.

        How it works:
          1. Repeated media IDs inside the batch are rejected up front.
             Otherwise two threads would race for the same (user, media)
             pair and which one wins would be random.
          2. Each remaining entry runs in its own thread with its own
             session.
          3. The cache is invalidated once per media item after all threads
             finish, not once per review.
        """
        results: list[tuple[bool, str]] = [(False, "Not processed.")] * len(entries)

        seen_media_ids: set[int] = set()
        runnable_indexes: list[int] = []
        for index, (media_id, _, _) in enumerate(entries):
            if media_id in seen_media_ids:
                results[index] = (
                    False,
                    "Repeated media ID in this batch; only the first is submitted.",
                )
            else:
                seen_media_ids.add(media_id)
                runnable_indexes.append(index)

        def submit(index: int) -> ReviewResult:
            media_id, rating, text = entries[index]
            return self._insert_review(user_id, media_id, rating, text)

        outcomes = self.executor.run_tasks_for_items(runnable_indexes, submit)

        changed_media_ids: set[int] = set()
        for index, outcome in zip(runnable_indexes, outcomes):
            if outcome is None:  # the task raised an unexpected exception
                results[index] = (False, "Unexpected error while saving this review.")
                continue
            ok, message, _ = outcome
            results[index] = (ok, message)
            if ok:
                changed_media_ids.add(entries[index][0])

        for media_id in changed_media_ids:
            self._invalidate_media_caches(media_id)

        return results

    # ── Update / delete ───────────────────────────────────────────────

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

    # ── Read ──────────────────────────────────────────────────────────

    def get_reviews_for_media(self, media_id: int) -> list[Review]:
        session = get_session()
        try:
            return self.repo.get_reviews_for_media(session, media_id)
        finally:
            session.close()

    def get_reviews_by_user(self, user_id: int) -> list[Review]:
        """Return every review written by the given user."""
        session = get_session()
        try:
            return self.repo.get_reviews_by_user(session, user_id)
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