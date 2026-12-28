"""Tests for media creation, searching, and filtering."""

import pytest
from app.database.models import Media
from app.repositories.media_repository import MediaRepository
from app.patterns.media_factory import MediaFactory


class TestMediaFactory:
    """Test the Factory Pattern for creating media."""

    def test_create_movie(self):
        media = MediaFactory.create("movie", "Test Movie", "Action", "A test movie", 2023)
        assert media.media_type == "movie"
        assert media.title == "Test Movie"
        assert media.genre == "Action"

    def test_create_web_series(self):
        media = MediaFactory.create("web_series", "Test Series", "Drama")
        assert media.media_type == "web_series"

    def test_create_song(self):
        media = MediaFactory.create("song", "Test Song", "Pop")
        assert media.media_type == "song"

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError, match="Unknown media type"):
            MediaFactory.create("podcast", "Test", "Talk")

    def test_strips_whitespace(self):
        media = MediaFactory.create("  movie  ", "  Title  ", "  Genre  ")
        assert media.media_type == "movie"
        assert media.title == "Title"
        assert media.genre == "Genre"


class TestMediaRepository:
    """Test MediaRepository CRUD and search operations."""

    def _add_sample_media(self, session, repo):
        items = [
            Media(title="Inception", media_type="movie", genre="Sci-Fi", release_year=2010),
            Media(title="The Office", media_type="web_series", genre="Comedy", release_year=2005),
            Media(title="Bohemian Rhapsody", media_type="song", genre="Rock", release_year=1975),
            Media(title="Interstellar", media_type="movie", genre="Sci-Fi", release_year=2014),
        ]
        for m in items:
            repo.create(session, m)
        return items

    def test_create_media(self, session):
        repo = MediaRepository()
        media = Media(title="Test", media_type="movie", genre="Action")
        created = repo.create(session, media)
        assert created.id is not None

    def test_get_all(self, session):
        repo = MediaRepository()
        self._add_sample_media(session, repo)
        all_media = repo.get_all(session)
        assert len(all_media) >= 4

    def test_search_by_title(self, session):
        repo = MediaRepository()
        self._add_sample_media(session, repo)
        results = repo.search_by_title(session, "inception")
        assert len(results) >= 1
        assert any("Inception" in m.title for m in results)

    def test_search_no_results(self, session):
        repo = MediaRepository()
        results = repo.search_by_title(session, "zzzznonexistent")
        assert len(results) == 0

    def test_filter_by_genre(self, session):
        repo = MediaRepository()
        self._add_sample_media(session, repo)
        results = repo.filter_by_genre(session, "Sci-Fi")
        assert len(results) >= 2

    def test_filter_by_type(self, session):
        repo = MediaRepository()
        self._add_sample_media(session, repo)
        results = repo.filter_by_type(session, "movie")
        assert len(results) >= 2
        assert all(m.media_type == "movie" for m in results)

    def test_get_by_id(self, session):
        repo = MediaRepository()
        media = Media(title="FindMe", media_type="song", genre="Pop")
        created = repo.create(session, media)
        found = repo.get_by_id(session, created.id)
        assert found is not None
        assert found.title == "FindMe"