"""
Factory Pattern — Media Factory

PROBLEM IT SOLVES:
    When adding a new media item the caller shouldn't need to know the
    internal details of model construction or validation.  The factory
    centralises object creation and enforces consistent rules (e.g.
    validating media_type) in one place.

    If we add a new media type later (e.g. "podcast"), we only need to
    update this factory — not every place that creates Media objects.

HOW IT WORKS:
    MediaFactory.create(media_type, ...) validates the type, applies
    any type-specific defaults, and returns a Media ORM instance ready
    to be persisted.
"""

import logging
from app.database.models import Media

logger = logging.getLogger(__name__)

VALID_MEDIA_TYPES = {"movie", "web_series", "song"}


class MediaFactory:
    """
    Creates Media model instances.

    Usage:
        media = MediaFactory.create(
            media_type="movie",
            title="Inception",
            genre="Sci-Fi",
            description="A mind-bending thriller",
            release_year=2010,
        )
    """

    @staticmethod
    def create(
        media_type: str,
        title: str,
        genre: str,
        description: str = "",
        release_year: int | None = None,
    ) -> Media:
        """
        Build and return a Media instance after validation.

        Raises ValueError if the media_type is not recognised.
        """
        media_type = media_type.strip().lower()
        if media_type not in VALID_MEDIA_TYPES:
            raise ValueError(
                f"Unknown media type '{media_type}'. "
                f"Choose from: {', '.join(sorted(VALID_MEDIA_TYPES))}"
            )

        media = Media(
            title=title.strip(),
            media_type=media_type,
            genre=genre.strip(),
            description=description.strip() if description else None,
            release_year=release_year,
        )
        logger.debug("Factory created %s: '%s'", media_type, title)
        return media