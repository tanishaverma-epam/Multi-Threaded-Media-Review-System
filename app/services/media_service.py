"""
Business logic for media management.
"""

import logging
from typing import Optional, Any

from app.database.connection import get_session
from app.database.models import Media
from app.repositories.media_repository import MediaRepository
from app.patterns.media_factory import MediaFactory
from app.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)


def _media_to_dict(media: Media) -> dict[str, Any]:
    """Serialise a Media ORM object to a plain dict (for caching)."""
    return {
        "id": media.id,
        "title": media.title,
        "media_type": media.media_type,
        "genre": media.genre,
        "description": media.description,
        "release_year": media.release_year,
        "created_at": media.created_at.isoformat() if media.created_at else None,
    }


def _dict_to_media(d: dict[str, Any]) -> Media:
    """Reconstruct a Media-like object from a dict (read-only, not attached to a session)."""
    m = Media(
        title=d["title"],
        media_type=d["media_type"],
        genre=d["genre"],
        description=d.get("description"),
        release_year=d.get("release_year"),
    )
    m.id = d["id"]
    return m


class MediaService:
    """Handles media creation, browsing, and searching."""

    def __init__(self) -> None:
        self.repo = MediaRepository()
        self.cache = RedisCache()

    def add_media(
        self,
        media_type: str,
        title: str,
        genre: str,
        description: str = "",
        release_year: int | None = None,
    ) -> tuple[bool, str, Optional[Media]]:
        """Create a new media item via the factory."""
        try:
            media = MediaFactory.create(
                media_type=media_type,
                title=title,
                genre=genre,
                description=description,
                release_year=release_year,
            )
        except ValueError as exc:
            return False, str(exc), None

        session = get_session()
        try:
            media = self.repo.create(session, media)
            # Invalidate list caches
            self.cache.delete(RedisCache.key_media_all())
            logger.info("Added media '%s' (id=%d)", media.title, media.id)
            return True, f"Media '{media.title}' added successfully!", media
        except Exception as exc:
            session.rollback()
            logger.error("Failed to add media: %s", exc)
            return False, f"Failed to add media: {exc}", None
        finally:
            session.close()

    def get_media(self, media_id: int) -> Optional[Media]:
        """Get a single media item by ID, using cache-aside."""
        cache_key = RedisCache.key_media_detail(media_id)
        cached = self.cache.get(cache_key)
        if cached is not None:
            return _dict_to_media(cached)

        session = get_session()
        try:
            media = self.repo.get_by_id(session, media_id)
            if media:
                self.cache.set(cache_key, _media_to_dict(media))
            return media
        finally:
            session.close()

    def browse_all(self) -> list[Media]:
        """Return all media items."""
        cache_key = RedisCache.key_media_all()
        cached = self.cache.get(cache_key)
        if cached is not None:
            return [_dict_to_media(d) for d in cached]

        session = get_session()
        try:
            media_list = self.repo.get_all(session)
            self.cache.set(cache_key, [_media_to_dict(m) for m in media_list])
            return media_list
        finally:
            session.close()

    def search_by_title(self, title: str) -> list[Media]:
        session = get_session()
        try:
            return self.repo.search_by_title(session, title)
        finally:
            session.close()

    def filter_by_genre(self, genre: str) -> list[Media]:
        session = get_session()
        try:
            return self.repo.filter_by_genre(session, genre)
        finally:
            session.close()

    def filter_by_type(self, media_type: str) -> list[Media]:
        session = get_session()
        try:
            return self.repo.filter_by_type(session, media_type)
        finally:
            session.close()

    def get_distinct_genres(self) -> list[str]:
        session = get_session()
        try:
            return self.repo.get_distinct_genres(session)
        finally:
            session.close()