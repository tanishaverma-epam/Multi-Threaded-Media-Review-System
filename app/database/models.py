"""
SQLAlchemy ORM models for the Media Review System.

Three main entities:
    - User    — people who use the app
    - Media   — movies, web series, and songs
    - Review  — a user's rating + text review for a media item

Relationships:
    User  1──▶ N  Review
    Media 1──▶ N  Review
    (A user can review many media items; a media item can have many reviews.)

A UniqueConstraint on (user_id, media_id) prevents the same user from
reviewing the same media item twice.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime,
    ForeignKey, UniqueConstraint, CheckConstraint, Index,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True, index=True)
    email = Column(String(120), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # One user → many reviews
    reviews = relationship(
        "Review", back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username='{self.username}')>"


class Media(Base):
    __tablename__ = "media"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False, index=True)
    media_type = Column(String(20), nullable=False)  # movie / web_series / song
    genre = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)
    release_year = Column(Integer, nullable=True)
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # One media item → many reviews
    reviews = relationship(
        "Review", back_populates="media", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "media_type IN ('movie', 'web_series', 'song')",
            name="ck_media_type",
        ),
        Index("ix_media_type_genre", "media_type", "genre"),
    )

    def __repr__(self) -> str:
        return f"<Media(id={self.id}, title='{self.title}', type='{self.media_type}')>"


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    media_id = Column(
        Integer, ForeignKey("media.id", ondelete="CASCADE"), nullable=False
    )
    rating = Column(Float, nullable=False)
    review_text = Column(Text, nullable=True)
    created_at = Column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = Column(
        DateTime, nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Back-populated relationships
    user = relationship("User", back_populates="reviews")
    media = relationship("Media", back_populates="reviews")

    __table_args__ = (
        # Prevent a user from reviewing the same media twice
        UniqueConstraint("user_id", "media_id", name="uq_user_media_review"),
        CheckConstraint("rating >= 1 AND rating <= 10", name="ck_rating_range"),
        Index("ix_review_media_id", "media_id"),
        Index("ix_review_user_id", "user_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<Review(id={self.id}, user_id={self.user_id}, "
            f"media_id={self.media_id}, rating={self.rating})>"
        )