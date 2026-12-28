"""Tests for review submission, updates, deletion, and rating calculations."""

import pytest
import bcrypt
from app.database.models import User, Media, Review
from app.repositories.review_repository import ReviewRepository
from app.repositories.user_repository import UserRepository
from app.repositories.media_repository import MediaRepository


def _pw() -> str:
    return bcrypt.hashpw(b"pw", bcrypt.gensalt()).decode()


def _setup(session):
    """Create a user and a media item, return (user, media)."""
    u_repo = UserRepository()
    m_repo = MediaRepository()
    user = u_repo.create(session, User(username="reviewer", email="rev@t.com", password_hash=_pw()))
    media = m_repo.create(session, Media(title="ReviewMe", media_type="movie", genre="Drama"))
    return user, media


class TestReviewRepository:

    def test_create_review(self, session):
        user, media = _setup(session)
        repo = ReviewRepository()
        review = Review(user_id=user.id, media_id=media.id, rating=8.5, review_text="Great!")
        created = repo.create(session, review)
        assert created.id is not None
        assert created.rating == 8.5

    def test_duplicate_review_raises(self, session):
        user, media = _setup(session)
        repo = ReviewRepository()
        repo.create(session, Review(user_id=user.id, media_id=media.id, rating=7.0))
        with pytest.raises(Exception):
            repo.create(session, Review(user_id=user.id, media_id=media.id, rating=8.0))

    def test_rating_boundaries(self, session):
        """Ratings outside 1-10 should be rejected by the CHECK constraint."""
        user, media = _setup(session)
        repo = ReviewRepository()
        # Rating of 0 should violate the check constraint
        with pytest.raises(Exception):
            repo.create(session, Review(user_id=user.id, media_id=media.id, rating=0))

    def test_get_reviews_for_media(self, session):
        u_repo = UserRepository()
        m_repo = MediaRepository()
        repo = ReviewRepository()
        media = m_repo.create(session, Media(title="Multi", media_type="song", genre="Pop"))
        u1 = u_repo.create(session, User(username="r1", email="r1@t.com", password_hash=_pw()))
        u2 = u_repo.create(session, User(username="r2", email="r2@t.com", password_hash=_pw()))
        repo.create(session, Review(user_id=u1.id, media_id=media.id, rating=7.0))
        repo.create(session, Review(user_id=u2.id, media_id=media.id, rating=9.0))
        reviews = repo.get_reviews_for_media(session, media.id)
        assert len(reviews) == 2

    def test_average_rating(self, session):
        u_repo = UserRepository()
        m_repo = MediaRepository()
        repo = ReviewRepository()
        media = m_repo.create(session, Media(title="AvgTest", media_type="movie", genre="Action"))
        u1 = u_repo.create(session, User(username="a1", email="a1@t.com", password_hash=_pw()))
        u2 = u_repo.create(session, User(username="a2", email="a2@t.com", password_hash=_pw()))
        repo.create(session, Review(user_id=u1.id, media_id=media.id, rating=8.0))
        repo.create(session, Review(user_id=u2.id, media_id=media.id, rating=6.0))
        avg = repo.average_rating_for_media(session, media.id)
        assert avg == 7.0

    def test_review_count(self, session):
        u_repo = UserRepository()
        m_repo = MediaRepository()
        repo = ReviewRepository()
        media = m_repo.create(session, Media(title="CntTest", media_type="song", genre="Jazz"))
        u1 = u_repo.create(session, User(username="c1", email="c1@t.com", password_hash=_pw()))
        repo.create(session, Review(user_id=u1.id, media_id=media.id, rating=5.0))
        count = repo.review_count_for_media(session, media.id)
        assert count == 1

    def test_update_review(self, session):
        user, media = _setup(session)
        repo = ReviewRepository()
        review = repo.create(session, Review(user_id=user.id, media_id=media.id, rating=5.0, review_text="ok"))
        updated = repo.update(session, review, rating=9.0, review_text="Wow!")
        assert updated.rating == 9.0
        assert updated.review_text == "Wow!"

    def test_delete_review(self, session):
        user, media = _setup(session)
        repo = ReviewRepository()
        review = repo.create(session, Review(user_id=user.id, media_id=media.id, rating=6.0))
        repo.delete(session, review)
        found = repo.get_by_id(session, review.id)
        assert found is None