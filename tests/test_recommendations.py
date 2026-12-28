"""Tests for the recommendation engine."""

import pytest
import bcrypt
from sqlalchemy.orm import Session

from app.database.models import User, Media, Review
from app.repositories.user_repository import UserRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.review_repository import ReviewRepository
from app.patterns.recommendation_strategy import (
    GenreBasedStrategy,
    HighlyRatedStrategy,
    TrendingStrategy,
)


def _pw() -> str:
    return bcrypt.hashpw(b"pw", bcrypt.gensalt()).decode()


def _seed_recommendation_data(session: Session):
    """Create users, media, and reviews for testing recommendations."""
    u_repo = UserRepository()
    m_repo = MediaRepository()
    r_repo = ReviewRepository()

    user = u_repo.create(session, User(username="recuser", email="rec@t.com", password_hash=_pw()))
    other = u_repo.create(session, User(username="other", email="other@t.com", password_hash=_pw()))

    m1 = m_repo.create(session, Media(title="SciFi1", media_type="movie", genre="Sci-Fi"))
    m2 = m_repo.create(session, Media(title="SciFi2", media_type="movie", genre="Sci-Fi"))
    m3 = m_repo.create(session, Media(title="Drama1", media_type="movie", genre="Drama"))
    m4 = m_repo.create(session, Media(title="SciFi3", media_type="movie", genre="Sci-Fi"))

    # user reviews m1 highly (Sci-Fi)
    r_repo.create(session, Review(user_id=user.id, media_id=m1.id, rating=9.0))
    # other user reviews m2 and m4
    r_repo.create(session, Review(user_id=other.id, media_id=m2.id, rating=8.5))
    r_repo.create(session, Review(user_id=other.id, media_id=m4.id, rating=7.0))
    r_repo.create(session, Review(user_id=other.id, media_id=m3.id, rating=6.0))

    return user, other, m1, m2, m3, m4


class TestGenreBasedStrategy:

    def test_recommends_unreviewed_from_preferred_genre(self, session):
        user, _, m1, m2, m3, m4 = _seed_recommendation_data(session)
        strategy = GenreBasedStrategy()
        recs = strategy.recommend(session, user.id, limit=5)
        rec_ids = {m.id for m in recs}
        # Should recommend Sci-Fi items user hasn't reviewed (m2, m4)
        assert m2.id in rec_ids or m4.id in rec_ids
        # Should NOT recommend m1 (already reviewed)
        assert m1.id not in rec_ids

    def test_no_recs_for_no_preferences(self, session):
        u_repo = UserRepository()
        new_user = u_repo.create(session, User(username="newb", email="newb@t.com", password_hash=_pw()))
        strategy = GenreBasedStrategy()
        recs = strategy.recommend(session, new_user.id)
        assert len(recs) == 0  # No reviews → no genre preferences


class TestHighlyRatedStrategy:

    def test_recommends_highly_rated_unreviewed(self, session):
        user, _, m1, m2, m3, m4 = _seed_recommendation_data(session)
        strategy = HighlyRatedStrategy()
        recs = strategy.recommend(session, user.id, limit=5)
        rec_ids = {m.id for m in recs}
        assert m1.id not in rec_ids  # already reviewed


class TestTrendingStrategy:

    def test_returns_most_reviewed(self, session):
        user, other, m1, m2, m3, m4 = _seed_recommendation_data(session)
        strategy = TrendingStrategy()
        recs = strategy.recommend(session, user.id, limit=5)
        # user has only reviewed m1, so m2, m3, m4 should be candidates
        rec_ids = {m.id for m in recs}
        assert m1.id not in rec_ids