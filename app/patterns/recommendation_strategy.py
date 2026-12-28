"""
Strategy Pattern — Recommendation Strategies

PROBLEM IT SOLVES:
    There are many reasonable ways to recommend media: by genre preference,
    by what's highest-rated overall, by what's trending.  Hard-coding one
    algorithm makes the system rigid.

    With the Strategy Pattern each algorithm is a separate class that
    implements a common interface.  The RecommendationService can switch
    strategies at runtime without changing its own code.

HOW IT WORKS:
    Every strategy implements `recommend(session, user_id, limit)` and
    returns a list of Media objects.  The service picks a strategy (or
    combines several) and calls it.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod

from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.database.models import Media, Review

logger = logging.getLogger(__name__)


class RecommendationStrategy(ABC):
    """Base class for all recommendation strategies."""

    @abstractmethod
    def recommend(
        self, session: Session, user_id: int, limit: int = 5
    ) -> list[Media]:
        """Return a list of recommended Media items for the given user."""
        ...


class GenreBasedStrategy(RecommendationStrategy):
    """
    Recommend media from genres the user has rated highly,
    excluding items the user has already reviewed.
    """

    def recommend(
        self, session: Session, user_id: int, limit: int = 5
    ) -> list[Media]:
        # Step 1: find genres the user likes (avg rating >= 6)
        genre_stmt = (
            select(Media.genre, func.avg(Review.rating).label("avg"))
            .join(Media, Review.media_id == Media.id)
            .where(Review.user_id == user_id)
            .group_by(Media.genre)
            .having(func.avg(Review.rating) >= 6)
            .order_by(func.avg(Review.rating).desc())
        )
        preferred_genres = [
            row[0] for row in session.execute(genre_stmt).all()
        ]
        if not preferred_genres:
            return []

        # Step 2: media already reviewed by user
        reviewed_ids_stmt = select(Review.media_id).where(
            Review.user_id == user_id
        )
        reviewed_ids = set(
            session.execute(reviewed_ids_stmt).scalars().all()
        )

        # Step 3: unreviewed media in preferred genres, ordered by avg rating
        sub = (
            select(
                Review.media_id,
                func.avg(Review.rating).label("avg_r"),
            )
            .group_by(Review.media_id)
            .subquery()
        )
        stmt = (
            select(Media)
            .outerjoin(sub, Media.id == sub.c.media_id)
            .where(
                Media.genre.in_(preferred_genres),
                Media.id.notin_(reviewed_ids) if reviewed_ids else True,
            )
            .order_by(sub.c.avg_r.desc().nullslast())
            .limit(limit)
        )
        results = list(session.execute(stmt).scalars().all())
        logger.debug(
            "GenreBasedStrategy returned %d items for user %d",
            len(results), user_id,
        )
        return results


class HighlyRatedStrategy(RecommendationStrategy):
    """
    Recommend the highest-rated media the user hasn't reviewed yet.
    """

    def recommend(
        self, session: Session, user_id: int, limit: int = 5
    ) -> list[Media]:
        reviewed_ids_stmt = select(Review.media_id).where(
            Review.user_id == user_id
        )
        reviewed_ids = set(
            session.execute(reviewed_ids_stmt).scalars().all()
        )

        sub = (
            select(
                Review.media_id,
                func.avg(Review.rating).label("avg_r"),
                func.count(Review.id).label("cnt"),
            )
            .group_by(Review.media_id)
            .having(func.count(Review.id) >= 1)
            .subquery()
        )
        stmt = (
            select(Media)
            .join(sub, Media.id == sub.c.media_id)
            .where(
                Media.id.notin_(reviewed_ids) if reviewed_ids else True,
            )
            .order_by(sub.c.avg_r.desc())
            .limit(limit)
        )
        results = list(session.execute(stmt).scalars().all())
        logger.debug(
            "HighlyRatedStrategy returned %d items for user %d",
            len(results), user_id,
        )
        return results


class TrendingStrategy(RecommendationStrategy):
    """
    Recommend media with the most reviews recently,
    excluding items the user already reviewed.
    """

    def recommend(
        self, session: Session, user_id: int, limit: int = 5
    ) -> list[Media]:
        reviewed_ids_stmt = select(Review.media_id).where(
            Review.user_id == user_id
        )
        reviewed_ids = set(
            session.execute(reviewed_ids_stmt).scalars().all()
        )

        sub = (
            select(
                Review.media_id,
                func.count(Review.id).label("cnt"),
                func.avg(Review.rating).label("avg_r"),
            )
            .group_by(Review.media_id)
            .subquery()
        )
        stmt = (
            select(Media)
            .join(sub, Media.id == sub.c.media_id)
            .where(
                Media.id.notin_(reviewed_ids) if reviewed_ids else True,
            )
            .order_by(sub.c.cnt.desc(), sub.c.avg_r.desc())
            .limit(limit)
        )
        results = list(session.execute(stmt).scalars().all())
        logger.debug(
            "TrendingStrategy returned %d items for user %d",
            len(results), user_id,
        )
        return results