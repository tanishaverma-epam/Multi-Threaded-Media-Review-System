"""
Seed the database with sample data for testing and demonstration.

Run:
    python -m scripts.seed_data
    OR
    python scripts/seed_data.py
"""

import sys
import os

# Allow running as `python scripts/seed_data.py` from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import configure_logging
from app.database.connection import init_db, get_session
from app.database.models import User, Media, Review
from app.services.user_service import UserService

configure_logging()
init_db()


def seed() -> None:
    """Insert sample users, media, and reviews."""
    user_service = UserService()

    # ── Users ─────────────────────────────────────────────────────────
    users_data = [
        ("alice", "alice@example.com", "pass1234"),
        ("bob", "bob@example.com", "pass1234"),
        ("charlie", "charlie@example.com", "pass1234"),
    ]
    user_ids: list[int] = []
    for uname, email, pwd in users_data:
        ok, msg, user = user_service.register(uname, email, pwd)
        if ok and user:
            user_ids.append(user.id)
            print(f"  ✔ User '{uname}' created (id={user.id})")
        else:
            print(f"  ⚠ {msg}")
            # Try to find existing
            session = get_session()
            from app.repositories.user_repository import UserRepository
            existing = UserRepository().get_by_email(session, email)
            if existing:
                user_ids.append(existing.id)
            session.close()

    # ── Media ─────────────────────────────────────────────────────────
    media_items = [
        Media(title="Inception", media_type="movie", genre="Sci-Fi",
              description="A thief who steals corporate secrets through dream-sharing technology.",
              release_year=2010),
        Media(title="The Shawshank Redemption", media_type="movie", genre="Drama",
              description="Two imprisoned men bond over a number of years.",
              release_year=1994),
        Media(title="Interstellar", media_type="movie", genre="Sci-Fi",
              description="A team of explorers travel through a wormhole in space.",
              release_year=2014),
        Media(title="The Dark Knight", media_type="movie", genre="Action",
              description="Batman raises the stakes in his war on crime.",
              release_year=2008),
        Media(title="Parasite", media_type="movie", genre="Thriller",
              description="Greed and class discrimination threaten a symbiotic relationship.",
              release_year=2019),
        Media(title="Breaking Bad", media_type="web_series", genre="Crime",
              description="A high school chemistry teacher turned meth manufacturer.",
              release_year=2008),
        Media(title="Stranger Things", media_type="web_series", genre="Sci-Fi",
              description="A group of young friends witness supernatural forces.",
              release_year=2016),
        Media(title="The Office", media_type="web_series", genre="Comedy",
              description="A mockumentary on a group of office workers.",
              release_year=2005),
        Media(title="Dark", media_type="web_series", genre="Sci-Fi",
              description="A missing child sets four families on a frantic quest.",
              release_year=2017),
        Media(title="Bohemian Rhapsody", media_type="song", genre="Rock",
              description="Iconic song by Queen.", release_year=1975),
        Media(title="Blinding Lights", media_type="song", genre="Pop",
              description="Hit single by The Weeknd.", release_year=2019),
        Media(title="Stairway to Heaven", media_type="song", genre="Rock",
              description="Classic rock ballad by Led Zeppelin.", release_year=1971),
        Media(title="Shape of You", media_type="song", genre="Pop",
              description="Chart-topping single by Ed Sheeran.", release_year=2017),
        Media(title="Hotel California", media_type="song", genre="Rock",
              description="Classic hit by the Eagles.", release_year=1977),
    ]

    session = get_session()
    try:
        for m in media_items:
            session.add(m)
        session.commit()
        print(f"  ✔ {len(media_items)} media items created")
    except Exception as exc:
        session.rollback()
        print(f"  ⚠ Media seed failed (may already exist): {exc}")
    finally:
        session.close()

    # ── Reviews ───────────────────────────────────────────────────────
    if len(user_ids) < 3:
        print("  ⚠ Not enough users to seed reviews.")
        return

    reviews_data = [
        # (user_index, media_id, rating, text)
        (0, 1, 9.5, "Mind-blowing visuals and a complex storyline!"),
        (0, 2, 10.0, "One of the greatest movies ever made."),
        (0, 3, 9.0, "An emotional journey through space and time."),
        (0, 6, 9.5, "Best TV series I've ever watched."),
        (0, 10, 8.5, "Timeless classic rock anthem."),
        (1, 1, 8.5, "Great concept, well executed."),
        (1, 4, 9.0, "Heath Ledger's Joker is unforgettable."),
        (1, 5, 9.5, "Brilliant social commentary."),
        (1, 7, 8.0, "Nostalgic and thrilling."),
        (1, 11, 8.0, "Catchy and unforgettable beat."),
        (2, 2, 9.0, "A masterpiece of storytelling."),
        (2, 3, 8.5, "Hans Zimmer's score is incredible."),
        (2, 6, 10.0, "Walter White's transformation is captivating."),
        (2, 8, 8.5, "Michael Scott is hilarious."),
        (2, 12, 9.0, "One of the greatest rock songs ever."),
    ]

    session = get_session()
    try:
        for user_idx, media_id, rating, text in reviews_data:
            review = Review(
                user_id=user_ids[user_idx],
                media_id=media_id,
                rating=rating,
                review_text=text,
            )
            session.add(review)
        session.commit()
        print(f"  ✔ {len(reviews_data)} reviews created")
    except Exception as exc:
        session.rollback()
        print(f"  ⚠ Review seed failed (may already exist): {exc}")
    finally:
        session.close()

    print("\n  🎉 Seed data loaded successfully!")


if __name__ == "__main__":
    print("\n  Seeding database...\n")
    seed()