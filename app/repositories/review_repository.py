"""
Repository for Review-related database operations.
"""

import logging
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select, func, delete

from app.database.models import Review, Media

logger = logging.getLogger(__name__)


class ReviewRepository:
    """Data-access methods for the Review table."""

    # ── Create ────────────────────────────────────────────────────────

    def create(self, session: Session, review: Review) -> Review:
        """Insert a new review. Raises IntegrityError on duplicate (user, media)."""
        session.add(review)
        session.commit()
        session.refresh(review)
        logger.debug(
            "Created review id=%s user=%s media=%s rating=%s",
            review.id, review.user_id, review.media_id, review.rating,
        )
        return review

    # ── Read ──────────────────────────────────────────────────────────

    def get_by_id(self, session: Session, review_id: int) -> Optional[Review]:
        return session.get(Review, review_id)

    def get_by_user_and_media(
        self, session: Session, user_id: int, media_id: int
    ) -> Optional[Review]:
        """Check whether a user has already reviewed a media item."""
        stmt = select(Review).where(
            Review.user_id == user_id, Review.media_id == media_id
        )
        return session.execute(stmt).scalar_one_or_none()

    def get_reviews_for_media(self, session: Session, media_id: int) -> list[Review]:
        """Return all reviews for a given media item."""
        stmt = (
            select(Review)
            .where(Review.media_id == media_id)
            .order_by(Review.created_at.desc())
        )
        return list(session.execute(stmt).scalars().all())

    def get_reviews_by_user(self, session: Session, user_id: int) -> list[Review]:
        """Return all reviews written by a specific user."""
        stmt = (
            select(Review)
            .where(Review.user_id == user_id)
            .order_by(Review.created_at.desc())
        )
        return list(session.execute(stmt).scalars().all())

    # ── Update ────────────────────────────────────────────────────────

    def update(
        self,
        session: Session,
        review: Review,
        rating: Optional[float] = None,
        review_text: Optional[str] = None,
    ) -> Review:
        """Update rating and/or text of an existing review."""
        from datetime import datetime, timezone

        if rating is not None:
            review.rating = rating
        if review_text is not None:
            review.review_text = review_text
        review.updated_at = datetime.now(timezone.utc)
        session.commit()
        session.refresh(review)
        logger.debug("Updated review id=%s", review.id)
        return review

    # ── Delete ────────────────────────────────────────────────────────

    def delete(self, session: Session, review: Review) -> None:
        """Remove a review from the database."""
        session.delete(review)
        session.commit()
        logger.debug("Deleted review id=%s", review.id)

    # ── Aggregations ──────────────────────────────────────────────────

    def average_rating_for_media(
        self, session: Session, media_id: int
    ) -> Optional[float]:
        """Return the average rating for a media item, or None if no reviews exist."""
        stmt = select(func.avg(Review.rating)).where(Review.media_id == media_id)
        result = session.execute(stmt).scalar()
        return round(float(result), 2) if result is not None else None

    def review_count_for_media(self, session: Session, media_id: int) -> int:
        """Return total number of reviews for a media item."""
        stmt = select(func.count(Review.id)).where(Review.media_id == media_id)
        return session.execute(stmt).scalar() or 0

    def media_ids_reviewed_by_user(self, session: Session, user_id: int) -> list[int]:
        """Return a list of media IDs that the given user has reviewed."""
        stmt = select(Review.media_id).where(Review.user_id == user_id)
        return list(session.execute(stmt).scalars().all())

    def average_ratings_all_media(
        self, session: Session
    ) -> list[tuple[int, float, int]]:
        """
        Return (media_id, avg_rating, review_count) for every media item that
        has at least one review, ordered by avg_rating descending.
        """
        stmt = (
            select(
                Review.media_id,
                func.avg(Review.rating).label("avg_rating"),
                func.count(Review.id).label("review_count"),
            )
            .group_by(Review.media_id)
            .order_by(func.avg(Review.rating).desc())
        )
        return list(session.execute(stmt).all())

    def user_genre_preferences(
        self, session: Session, user_id: int
    ) -> list[tuple[str, float]]:
        """
        Return (genre, avg_rating) for genres the user has reviewed,
        sorted by avg_rating descending.  This tells us which genres
        a user tends to rate highly.
        """
        stmt = (
            select(
                Media.genre,
                func.avg(Review.rating).label("avg_rating"),
            )
            .join(Media, Review.media_id == Media.id)
            .where(Review.user_id == user_id)
            .group_by(Media.genre)
            .order_by(func.avg(Review.rating).desc())
        )
        return list(session.execute(stmt).all())