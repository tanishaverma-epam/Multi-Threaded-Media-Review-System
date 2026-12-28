"""
Business logic for user management.
"""

import logging
from typing import Optional

import bcrypt

from app.database.connection import get_session
from app.database.models import User
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class UserService:
    """Handles registration, login, and user queries."""

    def __init__(self) -> None:
        self.repo = UserRepository()

    # ── Helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _hash_password(password: str) -> str:
        """Return a bcrypt hash of the plain-text password."""
        return bcrypt.hashpw(
            password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

    @staticmethod
    def _verify_password(password: str, hashed: str) -> bool:
        """Check a plain-text password against a bcrypt hash."""
        return bcrypt.checkpw(
            password.encode("utf-8"), hashed.encode("utf-8")
        )

    # ── Public API ────────────────────────────────────────────────────

    def register(
        self, username: str, email: str, password: str
    ) -> tuple[bool, str, Optional[User]]:
        """
        Register a new user.

        Returns (success: bool, message: str, user_or_none).
        """
        username = username.strip()
        email = email.strip().lower()

        if not username or not email or not password:
            return False, "Username, email, and password are required.", None

        if len(password) < 4:
            return False, "Password must be at least 4 characters.", None

        session = get_session()
        try:
            if self.repo.get_by_email(session, email):
                return False, f"Email '{email}' is already registered.", None
            if self.repo.get_by_username(session, username):
                return False, f"Username '{username}' is already taken.", None

            user = User(
                username=username,
                email=email,
                password_hash=self._hash_password(password),
            )
            user = self.repo.create(session, user)
            logger.info("Registered user '%s' (id=%d)", username, user.id)
            return True, "Registration successful!", user
        except Exception as exc:
            session.rollback()
            logger.error("Registration failed: %s", exc)
            return False, f"Registration failed: {exc}", None
        finally:
            session.close()

    def login(self, email: str, password: str) -> tuple[bool, str, Optional[User]]:
        """
        Authenticate a user by email and password.

        Returns (success, message, user_or_none).
        """
        email = email.strip().lower()
        session = get_session()
        try:
            user = self.repo.get_by_email(session, email)
            if user is None:
                return False, "No account found with that email.", None
            if not self._verify_password(password, user.password_hash):
                return False, "Incorrect password.", None
            logger.info("User '%s' logged in", user.username)
            return True, f"Welcome back, {user.username}!", user
        finally:
            session.close()

    def get_user(self, user_id: int) -> Optional[User]:
        """Return a user by ID."""
        session = get_session()
        try:
            return self.repo.get_by_id(session, user_id)
        finally:
            session.close()

    def list_users(self) -> list[User]:
        """Return all registered users."""
        session = get_session()
        try:
            return self.repo.get_all(session)
        finally:
            session.close()