"""
Repository for User-related database operations.

Every public method accepts an explicit SQLAlchemy Session so that
the caller (a service) controls the session lifecycle.  This also
makes multithreaded usage safe — each thread creates its own session.
"""

import logging
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.models import User

logger = logging.getLogger(__name__)


class UserRepository:
    """Data-access methods for the User table."""

    # ── Create ────────────────────────────────────────────────────────

    def create(self, session: Session, user: User) -> User:
        """Insert a new user and return the persisted object."""
        session.add(user)
        session.commit()
        session.refresh(user)
        logger.debug("Created user id=%s username='%s'", user.id, user.username)
        return user

    # ── Read ──────────────────────────────────────────────────────────

    def get_by_id(self, session: Session, user_id: int) -> Optional[User]:
        """Return a user by primary key, or None."""
        return session.get(User, user_id)

    def get_by_email(self, session: Session, email: str) -> Optional[User]:
        """Return a user by email address, or None."""
        stmt = select(User).where(User.email == email)
        return session.execute(stmt).scalar_one_or_none()

    def get_by_username(self, session: Session, username: str) -> Optional[User]:
        """Return a user by username, or None."""
        stmt = select(User).where(User.username == username)
        return session.execute(stmt).scalar_one_or_none()

    def get_all(self, session: Session) -> list[User]:
        """Return every registered user."""
        stmt = select(User).order_by(User.id)
        return list(session.execute(stmt).scalars().all())