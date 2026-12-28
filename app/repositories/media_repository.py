"""
Repository for Media-related database operations.
"""

import logging
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.models import Media

logger = logging.getLogger(__name__)


class MediaRepository:
    """Data-access methods for the Media table."""

    # ── Create ────────────────────────────────────────────────────────

    def create(self, session: Session, media: Media) -> Media:
        """Insert a new media item and return the persisted object."""
        session.add(media)
        session.commit()
        session.refresh(media)
        logger.debug("Created media id=%s title='%s'", media.id, media.title)
        return media

    # ── Read ──────────────────────────────────────────────────────────

    def get_by_id(self, session: Session, media_id: int) -> Optional[Media]:
        """Return a media item by primary key, or None."""
        return session.get(Media, media_id)

    def get_all(self, session: Session) -> list[Media]:
        """Return all media items ordered by title."""
        stmt = select(Media).order_by(Media.title)
        return list(session.execute(stmt).scalars().all())

    def search_by_title(self, session: Session, title: str) -> list[Media]:
        """Return media items whose title contains the search string (case-insensitive)."""
        stmt = select(Media).where(Media.title.ilike(f"%{title}%")).order_by(Media.title)
        return list(session.execute(stmt).scalars().all())

    def filter_by_genre(self, session: Session, genre: str) -> list[Media]:
        """Return media items matching the given genre (case-insensitive)."""
        stmt = select(Media).where(Media.genre.ilike(genre)).order_by(Media.title)
        return list(session.execute(stmt).scalars().all())

    def filter_by_type(self, session: Session, media_type: str) -> list[Media]:
        """Return media items of the given type (movie / web_series / song)."""
        stmt = select(Media).where(Media.media_type == media_type).order_by(Media.title)
        return list(session.execute(stmt).scalars().all())

    def get_ids(self, session: Session) -> list[int]:
        """Return a list of all media IDs."""
        stmt = select(Media.id)
        return list(session.execute(stmt).scalars().all())

    def get_distinct_genres(self, session: Session) -> list[str]:
        """Return a sorted list of unique genres."""
        stmt = select(Media.genre).distinct().order_by(Media.genre)
        return list(session.execute(stmt).scalars().all())