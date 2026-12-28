"""
Notification service for media items.

Generates notifications about recent activity on a media item:
  - Recent reviews
  - Rating milestones
  - Review count milestones
"""

import logging
from typing import Any

from app.database.connection import get_session
from app.repositories.review_repository import ReviewRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


class NotificationService:
    """Generate notifications for a media item based on its review activity."""

    def __init__(self) -> None:
        self.review_repo = ReviewRepository()
        self.media_repo = MediaRepository()
        self.user_repo = UserRepository()

    def get_notifications(self, media_id: int) -> list[dict[str, Any]]:
        """
        Return a list of notification dicts for the given media item.

        Each notification has:
            - icon: emoji indicator
            - message: human-readable string
        """
        session = get_session()
        try:
            media = self.media_repo.get_by_id(session, media_id)
            if media is None:
                return []

            notifications: list[dict[str, Any]] = []

            # ── Average rating info ───────────────────────────────────
            avg = self.review_repo.average_rating_for_media(session, media_id)
            count = self.review_repo.review_count_for_media(session, media_id)

            if avg is not None:
                notifications.append({
                    "icon": "⭐",
                    "message": f"Current average rating: {avg:.1f}/10 based on {count} review(s)",
                })

                if avg >= 9.0:
                    notifications.append({
                        "icon": "🏆",
                        "message": f"'{media.title}' is critically acclaimed with a {avg:.1f} average!",
                    })
                elif avg >= 7.0:
                    notifications.append({
                        "icon": "👍",
                        "message": f"'{media.title}' is well-received by reviewers.",
                    })
                elif avg < 5.0:
                    notifications.append({
                        "icon": "⚠️",
                        "message": f"'{media.title}' has mixed-to-negative reviews.",
                    })

            # ── Review count milestones ───────────────────────────────
            if count >= 10:
                notifications.append({
                    "icon": "🔥",
                    "message": f"Hot! '{media.title}' has reached {count} reviews!",
                })
            elif count >= 5:
                notifications.append({
                    "icon": "📈",
                    "message": f"Growing interest — {count} reviews so far.",
                })
            elif count == 0:
                notifications.append({
                    "icon": "📝",
                    "message": f"No reviews yet. Be the first to review '{media.title}'!",
                })

            # ── Recent reviews (last 3) ──────────────────────────────
            recent_reviews = self.review_repo.get_reviews_for_media(session, media_id)[:3]
            if recent_reviews:
                notifications.append({
                    "icon": "🔔",
                    "message": "Recent reviews:",
                })
                for review in recent_reviews:
                    user = self.user_repo.get_by_id(session, review.user_id)
                    username = user.username if user else "Unknown"
                    text_preview = ""
                    if review.review_text:
                        text_preview = (
                            review.review_text[:60] + "..."
                            if len(review.review_text) > 60
                            else review.review_text
                        )
                    notifications.append({
                        "icon": "  💬",
                        "message": f"{username} rated it ★ {review.rating}/10"
                                   + (f' — "{text_preview}"' if text_preview else ""),
                    })

            return notifications
        finally:
            session.close()