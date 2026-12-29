"""Concurrency tests for review submission (temporary file-based SQLite)."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from app.database import connection
from app.database.models import Base, Media, Review, User
from app.patterns.cache_singleton import CacheClient
from app.services.review_service import ReviewService


@pytest.fixture()
def factory(tmp_path, monkeypatch):
    """A session factory bound to a throwaway SQLite file in WAL mode."""
    db_file = (tmp_path / "concurrent.db").as_posix()
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 30},
    )

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    # Point the services at the temporary database and disable Redis.
    monkeypatch.setattr(connection, "SessionFactory", session_factory)
    monkeypatch.setattr(
        CacheClient, "_connect", lambda self: setattr(self, "client", None)
    )
    CacheClient.reset()

    yield session_factory

    CacheClient.reset()
    engine.dispose()


def _seed(session_factory, user_count: int, media_count: int):
    with session_factory() as session:
        users = [
            User(username=f"user{i}", email=f"user{i}@t.com", password_hash="x")
            for i in range(user_count)
        ]
        media = [
            Media(title=f"Media {i}", media_type="movie", genre="Drama")
            for i in range(media_count)
        ]
        session.add_all(users + media)
        session.commit()
        return [u.id for u in users], [m.id for m in media]


def _review_count(session_factory) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count(Review.id)))


def test_many_users_review_same_media_at_once(factory):
    user_ids, media_ids = _seed(factory, user_count=8, media_count=1)
    service = ReviewService()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(lambda uid: service.add_review(uid, media_ids[0], 8.0), user_ids)
        )

    assert all(ok for ok, _, _ in results)
    assert _review_count(factory) == 8


def test_same_user_same_media_only_one_succeeds(factory):
    user_ids, media_ids = _seed(factory, user_count=1, media_count=1)
    service = ReviewService()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                lambda _: service.add_review(user_ids[0], media_ids[0], 7.0),
                range(8),
            )
        )

    assert sum(1 for ok, _, _ in results if ok) == 1
    assert _review_count(factory) == 1


def test_bulk_add_reviews_handles_repeats_and_bad_input(factory):
    user_ids, media_ids = _seed(factory, user_count=1, media_count=3)
    service = ReviewService()

    entries = [
        (media_ids[0], 8.0, "first"),
        (media_ids[1], 7.0, "second"),
        (media_ids[0], 5.0, "repeat of the first media"),
        (media_ids[2], 11.0, "rating out of range"),
        (9999, 8.0, "media does not exist"),
    ]
    results = service.bulk_add_reviews(user_ids[0], entries)

    assert [ok for ok, _ in results] == [True, True, False, False, False]
    assert _review_count(factory) == 2