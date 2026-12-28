"""Tests for user registration and management."""

import pytest
from app.database.models import User
from app.repositories.user_repository import UserRepository

import bcrypt


def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


class TestUserRepository:
    """Test UserRepository CRUD operations."""

    def test_create_user(self, session):
        repo = UserRepository()
        user = User(username="testuser", email="test@example.com", password_hash=_hash("pass"))
        created = repo.create(session, user)
        assert created.id is not None
        assert created.username == "testuser"
        assert created.email == "test@example.com"

    def test_get_by_email(self, session):
        repo = UserRepository()
        user = User(username="alice", email="alice@test.com", password_hash=_hash("pw"))
        repo.create(session, user)
        found = repo.get_by_email(session, "alice@test.com")
        assert found is not None
        assert found.username == "alice"

    def test_get_by_email_not_found(self, session):
        repo = UserRepository()
        found = repo.get_by_email(session, "nonexistent@test.com")
        assert found is None

    def test_duplicate_email_raises(self, session):
        repo = UserRepository()
        user1 = User(username="u1", email="dup@test.com", password_hash=_hash("pw"))
        repo.create(session, user1)
        user2 = User(username="u2", email="dup@test.com", password_hash=_hash("pw"))
        with pytest.raises(Exception):
            repo.create(session, user2)

    def test_duplicate_username_raises(self, session):
        repo = UserRepository()
        user1 = User(username="samename", email="a@test.com", password_hash=_hash("pw"))
        repo.create(session, user1)
        user2 = User(username="samename", email="b@test.com", password_hash=_hash("pw"))
        with pytest.raises(Exception):
            repo.create(session, user2)

    def test_get_all(self, session):
        repo = UserRepository()
        repo.create(session, User(username="x1", email="x1@t.com", password_hash=_hash("p")))
        repo.create(session, User(username="x2", email="x2@t.com", password_hash=_hash("p")))
        all_users = repo.get_all(session)
        assert len(all_users) >= 2

    def test_get_by_id(self, session):
        repo = UserRepository()
        user = User(username="byid", email="byid@t.com", password_hash=_hash("p"))
        created = repo.create(session, user)
        found = repo.get_by_id(session, created.id)
        assert found is not None
        assert found.username == "byid"