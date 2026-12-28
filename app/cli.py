"""
CLI interface — every operation is a standalone command.

Each command is run as:
    python media_review.py --<command> [arguments]

Login state is saved to .session.json so it persists between commands.

AUTHENTICATION (interactive prompts for credentials):
    python media_review.py --register
    python media_review.py --login
    python media_review.py --logout
    python media_review.py --whoami

MEDIA:
    python media_review.py --list
    python media_review.py --search <title>
    python media_review.py --browse
    python media_review.py --browse-type <movie|web_series|song>
    python media_review.py --browse-genre <genre>
    python media_review.py --add-media

REVIEWS:
    python media_review.py --review <media_id> <rating> <comment>
    python media_review.py --bulk-review <file_path>
    python media_review.py --view-reviews <media_id>
    python media_review.py --my-reviews
    python media_review.py --update-review <review_id> <rating> [new text]
    python media_review.py --delete-review <review_id>

DISCOVERY:
    python media_review.py --top-rated
    python media_review.py --trending
    python media_review.py --recommend <user_id>
    python media_review.py --notification <media_id>
    python media_review.py --stats

UTILITY:
    python media_review.py --clear-cache
    python media_review.py --commands
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from app.services.user_service import UserService
from app.services.media_service import MediaService
from app.services.review_service import ReviewService
from app.services.recommendation_service import RecommendationService
from app.services.statistics_service import StatisticsService
from app.services.notification_service import NotificationService
from app.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)

# ── Service instances ─────────────────────────────────────────────────
user_service = UserService()
media_service = MediaService()
review_service = ReviewService()
recommendation_service = RecommendationService()
statistics_service = StatisticsService()
notification_service = NotificationService()
cache = RedisCache()

# ── Session persistence ──────────────────────────────────────────────
SESSION_FILE = Path(".session.json")


def _save_session(user_id: int, username: str) -> None:
    """Save login state to a file so the next command knows who is logged in."""
    SESSION_FILE.write_text(json.dumps({"user_id": user_id, "username": username}))


def _load_session() -> tuple[int | None, str | None]:
    """Load saved login state. Returns (user_id, username) or (None, None)."""
    if not SESSION_FILE.exists():
        return None, None
    try:
        data = json.loads(SESSION_FILE.read_text())
        return data["user_id"], data["username"]
    except (json.JSONDecodeError, KeyError):
        return None, None


def _clear_session() -> None:
    """Delete the session file (logout)."""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()


def _require_login() -> tuple[int, str]:
    """
    Check that a user is logged in.
    If not, print an error and exit immediately.
    """
    user_id, username = _load_session()
    if user_id is None:
        print("\n  ✘ You are not logged in.")
        print("  Run: python media_review.py --login")
        sys.exit(1)
    return user_id, username


# ═══════════════════════════════════════════════════════════════════════
#  Display helpers
# ═══════════════════════════════════════════════════════════════════════

def _header(text: str) -> None:
    print(f"\n{'=' * 55}")
    print(f"  {text}")
    print(f"{'=' * 55}")


def _separator() -> None:
    print("-" * 55)


# ═══════════════════════════════════════════════════════════════════════
#  Command: --register
# ═══════════════════════════════════════════════════════════════════════

def cmd_register(args: argparse.Namespace) -> None:
    """Register a new user. Prompts for username, email, password."""
    _header("Register")
    username = input("  Username : ").strip()
    email = input("  Email    : ").strip()
    password = input("  Password : ").strip()

    if not username or not email or not password:
        print("\n  ✘ All fields are required.")
        sys.exit(1)

    ok, msg, user = user_service.register(username, email, password)
    print(f"\n  {'✔' if ok else '✘'}{msg}")

    if ok and user:
        _save_session(user.id, user.username)
        print(f"  You are now logged in as '{user.username}' (ID: {user.id}).")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --login
# ═══════════════════════════════════════════════════════════════════════

def cmd_login(args: argparse.Namespace) -> None:
    """Log in. Prompts for email and password."""
    _header("Login")
    email = input("  Email    : ").strip()
    password = input("  Password : ").strip()

    if not email or not password:
        print("\n  ✘ Email and password are required.")
        sys.exit(1)

    ok, msg, user = user_service.login(email, password)
    print(f"\n  {'✔' if ok else '✘'}{msg}")

    if ok and user:
        _save_session(user.id, user.username)
        print(f"  Session saved. Logged in as '{user.username}' (ID: {user.id}).")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --logout
# ═══════════════════════════════════════════════════════════════════════

def cmd_logout(args: argparse.Namespace) -> None:
    """Clear saved session."""
    _, username = _load_session()
    _clear_session()
    if username:
        print(f"\n  ✔ Logged out from '{username}'.")
    else:
        print("\n  ✔ No active session to clear.")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --whoami
# ═══════════════════════════════════════════════════════════════════════

def cmd_whoami(args: argparse.Namespace) -> None:
    """Show current login status."""
    user_id, username = _load_session()
    if user_id:
        print(f"\n  ✔ Logged in as: {username} (ID: {user_id})")
    else:
        print("\n  ✘ Not logged in.")
        print("  Run: python media_review.py --login")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --list
# ═══════════════════════════════════════════════════════════════════════

def cmd_list(args: argparse.Namespace) -> None:
    """View all media."""
    _header("All Media")
    items = media_service.browse_all()
    if not items:
        print("\n  No media found. Run: python -m scripts.seed_data")
        return
    print()
    print(f"  {'ID':<5}{'Title':<30}{'Type':<12}{'Genre':<12}{'Year':<6}{'Rating'}")
    _separator()
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        year_str = str(m.release_year) if m.release_year else "N/A"
        print(f"  {m.id:<5}{m.title:<30}{m.media_type:<12}{m.genre:<12}{year_str:<6}{avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --search <title>
# ═══════════════════════════════════════════════════════════════════════

def cmd_search(args: argparse.Namespace) -> None:
    """Search media by title."""
    title = " ".join(args.search)
    _header(f"Search: '{title}'")
    items = media_service.search_by_title(title)
    if not items:
        print(f"\n  No media found matching '{title}'.")
        return
    print()
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        print(f"  [{m.id}] {m.title} ({m.media_type}) | {m.genre} | {avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --review <media_id> <rating> <comment>
# ═══════════════════════════════════════════════════════════════════════

def cmd_review(args: argparse.Namespace) -> None:
    """Submit a single review."""
    user_id, username = _require_login()

    parts = args.review
    if len(parts) < 2:
        print("\n  ✘ Usage: python media_review.py --review <media_id> <rating> [comment]")
        print("  Example: python media_review.py --review 1 8.5 \"Amazing movie\"")
        sys.exit(1)

    try:
        media_id = int(parts[0])
        rating = float(parts[1])
    except ValueError:
        print("\n  ✘ media_id must be an integer, rating must be a number (1-10).")
        sys.exit(1)

    comment = " ".join(parts[2:]) if len(parts) > 2 else ""

    media = media_service.get_media(media_id)
    if media is None:
        print(f"\n  ✘ Media with ID {media_id} not found.")
        sys.exit(1)

    _header("Submit Review")
    print(f"  User    : {username}")
    print(f"  Media   : {media.title} (ID: {media.id})")
    print(f"  Rating  : {rating}")
    print(f"  Comment : {comment or '(none)'}")

    ok, msg, _ = review_service.add_review(
        user_id=user_id,
        media_id=media_id,
        rating=rating,
        review_text=comment,
    )
    print(f"\n  {'✔' if ok else '✘'}{msg}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --bulk-review <file>
# ═══════════════════════════════════════════════════════════════════════

def cmd_bulk_review(args: argparse.Namespace) -> None:
    """Submit multiple reviews from a file.

    File format (one per line):
        media_id, rating, comment
    Example file:
        1, 8.5, Amazing movie
        3, 7.0, Good but slow
    Lines starting with # are skipped.
    """
    user_id, username = _require_login()

    file_path = Path(args.bulk_review)
    if not file_path.exists():
        print(f"\n  ✘ File not found: {file_path}")
        sys.exit(1)

    _header("Bulk Review")
    print(f"  User: {username}")
    print(f"  File: {file_path}")
    _separator()

    lines = file_path.read_text(encoding="utf-8").strip().splitlines()
    success_count = 0
    fail_count = 0

    for line_num, line in enumerate(lines, start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        file_parts = line.split(",", maxsplit=2)
        if len(file_parts) < 2:
            print(f"  Line {line_num}: ✘ Invalid format (expected: media_id, rating, comment)")
            fail_count += 1
            continue

        try:
            media_id = int(file_parts[0].strip())
            rating = float(file_parts[1].strip())
            comment = file_parts[2].strip() if len(file_parts) > 2 else ""
        except ValueError:
            print(f"  Line {line_num}: ✘ Invalid media_id or rating")
            fail_count += 1
            continue

        ok, msg, _ = review_service.add_review(
            user_id=user_id,
            media_id=media_id,
            rating=rating,
            review_text=comment,
        )
        status = "✔" if ok else "✘"
        print(f"  Line {line_num}: {status} Media {media_id} — {msg}")
        if ok:
            success_count += 1
        else:
            fail_count += 1

    _separator()
    print(f"\n  Results: {success_count} succeeded, {fail_count} failed")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --top-rated
# ═══════════════════════════════════════════════════════════════════════

def cmd_top_rated(args: argparse.Namespace) -> None:
    """Show highest-rated media."""
    _header("Top Rated Media")
    top = statistics_service.get_top_rated(5)
    if not top:
        print("\n  No rated media yet.")
        return
    print()
    for i, s in enumerate(top, 1):
        print(
            f"  {i}. {s['title']} ({s['media_type']}) "
            f"— ★ {s['avg_rating']:.1f}/10  ({s['review_count']} reviews)"
        )


# ═══════════════════════════════════════════════════════════════════════
#  Command: --recommend <user_id>
# ═══════════════════════════════════════════════════════════════════════

def cmd_recommend(args: argparse.Namespace) -> None:
    """Get recommendations for a user."""
    target_user_id = args.recommend

    user = user_service.get_user(target_user_id)
    if user is None:
        print(f"\n  ✘ User with ID {target_user_id} not found.")
        sys.exit(1)

    _header(f"Recommendations for {user.username}")
    recs = recommendation_service.get_recommendations(target_user_id, limit=5)
    if not recs:
        print("\n  No recommendations available.")
        print("  This user needs to review some media first.")
        return
    print()
    for i, m in enumerate(recs, 1):
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "Unrated"
        print(f"  {i}. {m.title} ({m.media_type}) | {m.genre} | {avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --notification <media_id>
# ═══════════════════════════════════════════════════════════════════════

def cmd_notification(args: argparse.Namespace) -> None:
    """Get notifications for a media item."""
    media_id = args.notification

    media = media_service.get_media(media_id)
    if media is None:
        print(f"\n  ✘ Media with ID {media_id} not found.")
        sys.exit(1)

    _header(f"Notifications: {media.title}")
    notifications = notification_service.get_notifications(media_id)
    if not notifications:
        print("\n  No notifications for this media.")
        return
    print()
    for note in notifications:
        print(f"  {note['icon']}{note['message']}")
    print()


# ═══════════════════════════════════════════════════════════════════════
#  Command: --view-reviews <media_id>
# ═══════════════════════════════════════════════════════════════════════

def cmd_view_reviews(args: argparse.Namespace) -> None:
    """View all reviews for a media item."""
    media_id = args.view_reviews

    media = media_service.get_media(media_id)
    if media is None:
        print(f"\n  ✘ Media with ID {media_id} not found.")
        sys.exit(1)

    avg = review_service.get_average_rating(media_id)
    count = review_service.get_review_count(media_id)
    _header(f"Reviews: {media.title}")
    print(f"  Average: {avg or 'N/A'} | Total: {count} reviews")
    _separator()

    reviews = review_service.get_reviews_for_media(media_id)
    if not reviews:
        print("\n  No reviews yet.")
        return
    print()
    for r in reviews:
        user = user_service.get_user(r.user_id)
        uname = user.username if user else "Unknown"
        print(f"  Review ID: {r.id} | {uname} — ★ {r.rating}/10")
        if r.review_text:
            print(f"  Comment  : {r.review_text}")
        print()


# ═══════════════════════════════════════════════════════════════════════
#  Command: --my-reviews
# ═══════════════════════════════════════════════════════════════════════

def cmd_my_reviews(args: argparse.Namespace) -> None:
    """Show all reviews by the logged-in user."""
    user_id, username = _require_login()
    _header(f"My Reviews ({username})")

    reviews = review_service.get_reviews_by_user(user_id)
    if not reviews:
        print("\n  You haven't written any reviews yet.")
        return
    print()
    for r in reviews:
        media = media_service.get_media(r.media_id)
        title = media.title if media else "Unknown"
        print(f"  Review ID: {r.id} | {title} | ★ {r.rating}/10")
        if r.review_text:
            print(f"  Comment  : {r.review_text}")
        print()


# ═══════════════════════════════════════════════════════════════════════
#  Command: --update-review <review_id> <rating> [text]
# ═══════════════════════════════════════════════════════════════════════

def cmd_update_review(args: argparse.Namespace) -> None:
    """Update a review."""
    user_id, username = _require_login()

    parts = args.update_review
    if not parts:
        print("\n  ✘ Usage: python media_review.py --update-review <review_id> <new_rating> [new text]")
        sys.exit(1)

    try:
        review_id = int(parts[0])
    except ValueError:
        print("\n  ✘ review_id must be a number.")
        sys.exit(1)

    new_rating = None
    new_text = None

    if len(parts) >= 2:
        try:
            new_rating = float(parts[1])
        except ValueError:
            # Not a number — treat everything after ID as text
            new_text = " ".join(parts[1:])

    if new_rating is not None and len(parts) >= 3:
        new_text = " ".join(parts[2:])

    if new_rating is None and new_text is None:
        print("\n  ✘ Provide a new rating and/or new review text.")
        print("  Example: python media_review.py --update-review 3 9.0 \"Changed my mind\"")
        sys.exit(1)

    _header("Update Review")
    ok, msg = review_service.update_review(
        review_id=review_id,
        user_id=user_id,
        rating=new_rating,
        review_text=new_text,
    )
    print(f"\n  {'✔' if ok else '✘'}{msg}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --delete-review <review_id>
# ═══════════════════════════════════════════════════════════════════════

def cmd_delete_review(args: argparse.Namespace) -> None:
    """Delete a review."""
    user_id, username = _require_login()
    review_id = args.delete_review

    _header("Delete Review")
    ok, msg = review_service.delete_review(review_id, user_id)
    print(f"\n  {'✔' if ok else '✘'}{msg}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --browse
# ═══════════════════════════════════════════════════════════════════════

def cmd_browse(args: argparse.Namespace) -> None:
    """Browse all media."""
    _header("Browse Media")
    items = media_service.browse_all()
    if not items:
        print("\n  No media found.")
        return
    _separator()
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        year_str = str(m.release_year) if m.release_year else "N/A"
        print(f"  [{m.id}] {m.title} ({m.media_type}) | {m.genre} | {year_str} | {avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --browse-type <type>
# ═══════════════════════════════════════════════════════════════════════

def cmd_browse_type(args: argparse.Namespace) -> None:
    """Browse by media type."""
    media_type = args.browse_type.strip().lower()
    _header(f"Browse: {media_type}")
    items = media_service.filter_by_type(media_type)
    if not items:
        print(f"\n  No media found with type '{media_type}'.")
        return
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        print(f"  [{m.id}] {m.title} | {m.genre} | {avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --browse-genre <genre>
# ═══════════════════════════════════════════════════════════════════════

def cmd_browse_genre(args: argparse.Namespace) -> None:
    """Browse by genre."""
    genre = args.browse_genre
    _header(f"Browse: {genre}")
    items = media_service.filter_by_genre(genre)
    if not items:
        genres = media_service.get_distinct_genres()
        print(f"\n  No media found in genre '{genre}'.")
        if genres:
            print(f"  Available genres: {', '.join(genres)}")
        return
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        print(f"  [{m.id}] {m.title} ({m.media_type}) | {avg_str}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --add-media (interactive prompts)
# ═══════════════════════════════════════════════════════════════════════

def cmd_add_media(args: argparse.Namespace) -> None:
    """Add a new media item. Prompts for details."""
    _require_login()
    _header("Add Media")

    title = input("  Title            : ").strip()
    if not title:
        print("\n  ✘ Title is required.")
        sys.exit(1)

    print("  Types: movie, web_series, song")
    media_type = input("  Type             : ").strip().lower()
    genre = input("  Genre            : ").strip()
    description = input("  Description (opt): ").strip()
    year_str = input("  Release year (opt): ").strip()
    year = int(year_str) if year_str.isdigit() else None

    if not media_type or not genre:
        print("\n  ✘ Type and genre are required.")
        sys.exit(1)

    ok, msg, media = media_service.add_media(
        media_type=media_type,
        title=title,
        genre=genre,
        description=description,
        release_year=year,
    )
    print(f"\n  {'✔' if ok else '✘'}{msg}")
    if ok and media:
        print(f"  Media ID: {media.id}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --trending
# ═══════════════════════════════════════════════════════════════════════

def cmd_trending(args: argparse.Namespace) -> None:
    """Show trending media."""
    _header("Trending Media")
    trending = recommendation_service.get_trending(limit=5)
    if not trending:
        print("\n  No trending media yet.")
        return
    print()
    for i, t in enumerate(trending, 1):
        print(
            f"  {i}. {t['title']} ({t['media_type']}) "
            f"— ★ {t['avg_rating']:.1f}/10  ({t['review_count']} reviews)"
        )


# ═══════════════════════════════════════════════════════════════════════
#  Command: --stats
# ═══════════════════════════════════════════════════════════════════════

def cmd_stats(args: argparse.Namespace) -> None:
    """Show application statistics."""
    _header("Application Statistics")
    stats = statistics_service.get_all_media_stats()
    if not stats:
        print("\n  No media in the system.")
        return

    total_media = len(stats)
    total_reviews = sum(s["review_count"] for s in stats)
    rated = [s for s in stats if s["avg_rating"] is not None]

    print(f"\n  Total media items : {total_media}")
    print(f"  Total reviews     : {total_reviews}")
    if rated:
        overall_avg = sum(s["avg_rating"] for s in rated) / len(rated)
        print(f"  Overall avg rating: {overall_avg:.2f}/10")

    print(f"\n  {'Title':<30}{'Type':<12}{'Avg':<8}{'Reviews'}")
    _separator()
    for s in stats:
        avg_str = f"{s['avg_rating']:.1f}" if s["avg_rating"] else "-"
        print(f"  {s['title']:<30}{s['media_type']:<12}{avg_str:<8}{s['review_count']}")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --clear-cache
# ═══════════════════════════════════════════════════════════════════════

def cmd_clear_cache(args: argparse.Namespace) -> None:
    """Clear the Redis cache."""
    _header("Clear Cache")
    if cache.clear_all():
        print("\n  ✔ Cache cleared successfully.")
    else:
        print("\n  ⚠ Cache not available or already empty.")


# ═══════════════════════════════════════════════════════════════════════
#  Command: --commands (show all commands)
# ═══════════════════════════════════════════════════════════════════════

def cmd_commands(args: argparse.Namespace) -> None:
    """Show all available commands with examples."""
    print("""

                     Media Review System — All Commands                      

  AUTHENTICATION                                                          
  ──────────────────────────────────────────────────────────────────────  
  python run.py --register          Register (prompts for input) 
  python run.py --login             Login (prompts for input)    
  python run.py --logout            Logout                       
  python run.py --whoami            Show current login status    
                                                                          
  MEDIA                                                                   
  ──────────────────────────────────────────────────────────────────────  
  python run.py --list              View all media               
  python run.py --search Inception  Search by title                          
  python run.py --browse-type movie Filter by type               
  python run.py --browse-genre Rock Filter by genre               
  python run.py --add-media         Add media (prompts for input) 
                                                                           
  REVIEWS                                                                  
  ──────────────────────────────────────────────────────────────────────   
  python run.py --review 1 8.5 "Amazing movie"                    
  python run.py --bulk-review reviews.csv                         
  python run.py --view-reviews 1    See reviews for media ID 1    
  python run.py --my-reviews        See your own reviews          
  python run.py --update-review 3 9.0 "Changed my mind"           
  python run.py --delete-review 3   Delete review ID 3            
                                                                           
  DISCOVERY                                                                
  ──────────────────────────────────────────────────────────────────────   
  python run.py --top-rated         Highest rated media           
  python run.py --trending          Most reviewed media           
  python run.py --recommend 1       Recommendations for user 1    
  python run.py --notification 1    Activity on media ID 1        
  python run.py --stats             Overall statistics            
                                                                           
  UTILITY                                                                  
  ──────────────────────────────────────────────────────────────────────   
  python run.py --clear-cache       Flush Redis cache             
  python run.py --commands          Show this help                
                                                                           
  BULK REVIEW FILE FORMAT (reviews.csv):                                   
  ──────────────────────────────────────────────────────────────────────   
  # media_id, rating, comment                                              
  1, 9.0, Incredible storytelling                                           
  3, 8.5, Hans Zimmer's score is phenomenal                                 
  5, 7.0, Good but overhyped                                                
                                                                            
    """)


# ═══════════════════════════════════════════════════════════════════════
#  Argument parser
# ═══════════════════════════════════════════════════════════════════════

def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with all commands."""
    parser = argparse.ArgumentParser(
        prog="python media_review.py",
        description="Media Review System — CLI tool for reviewing and discovering media",
        add_help=True,
    )

    # Authentication
    parser.add_argument("--register", action="store_true", help="Register a new user")
    parser.add_argument("--login", action="store_true", help="Login")
    parser.add_argument("--logout", action="store_true", help="Logout")
    parser.add_argument("--whoami", action="store_true", help="Show current login status")

    # Media
    parser.add_argument("--list", action="store_true", help="View all media")
    parser.add_argument("--search", nargs="+", metavar="TITLE", help="Search media by title")
    parser.add_argument("--browse", action="store_true", help="Browse all media")
    parser.add_argument("--browse-type", type=str, metavar="TYPE", help="Browse by type (movie/web_series/song)")
    parser.add_argument("--browse-genre", type=str, metavar="GENRE", help="Browse by genre")
    parser.add_argument("--add-media", action="store_true", help="Add new media (interactive)")

    # Reviews
    parser.add_argument("--review", nargs="+", metavar="ARG", help="Submit review: <media_id> <rating> [comment]")
    parser.add_argument("--bulk-review", metavar="FILE", help="Submit reviews from file")
    parser.add_argument("--view-reviews", type=int, metavar="MEDIA_ID", help="View reviews for a media item")
    parser.add_argument("--my-reviews", action="store_true", help="View your reviews")
    parser.add_argument("--update-review", nargs="+", metavar="ARG", help="Update review: <review_id> <rating> [text]")
    parser.add_argument("--delete-review", type=int, metavar="REVIEW_ID", help="Delete a review")

    # Discovery
    parser.add_argument("--top-rated", action="store_true", help="Show top-rated media")
    parser.add_argument("--trending", action="store_true", help="Show trending media")
    parser.add_argument("--recommend", type=int, metavar="USER_ID", help="Get recommendations for a user")
    parser.add_argument("--notification", type=int, metavar="MEDIA_ID", help="Get notifications for media")
    parser.add_argument("--stats", action="store_true", help="View application statistics")

    # Utility
    parser.add_argument("--clear-cache", action="store_true", help="Clear Redis cache")
    parser.add_argument("--commands", action="store_true", help="Show all commands with examples")

    return parser


# ═══════════════════════════════════════════════════════════════════════
#  Command router
# ═══════════════════════════════════════════════════════════════════════

def run_cli() -> None:
    """Parse command-line arguments and execute the matching command."""
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.commands:
            cmd_commands(args)
        elif args.register:
            cmd_register(args)
        elif args.login:
            cmd_login(args)
        elif args.logout:
            cmd_logout(args)
        elif args.whoami:
            cmd_whoami(args)
        elif args.list:
            cmd_list(args)
        elif args.search:
            cmd_search(args)
        elif args.browse:
            cmd_browse(args)
        elif args.browse_type:
            cmd_browse_type(args)
        elif args.browse_genre:
            cmd_browse_genre(args)
        elif args.add_media:
            cmd_add_media(args)
        elif args.review:
            cmd_review(args)
        elif args.bulk_review:
            cmd_bulk_review(args)
        elif args.view_reviews is not None:
            cmd_view_reviews(args)
        elif args.my_reviews:
            cmd_my_reviews(args)
        elif args.update_review:
            cmd_update_review(args)
        elif args.delete_review is not None:
            cmd_delete_review(args)
        elif args.top_rated:
            cmd_top_rated(args)
        elif args.trending:
            cmd_trending(args)
        elif args.recommend is not None:
            cmd_recommend(args)
        elif args.notification is not None:
            cmd_notification(args)
        elif args.stats:
            cmd_stats(args)
        elif args.clear_cache:
            cmd_clear_cache(args)
        else:
            print("\n  Media Review System v1.0")
            print("  No command given. Use --commands to see all available commands.\n")
            parser.print_help()

    except KeyboardInterrupt:
        print("\n  Cancelled.")
    except SystemExit:
        raise
    except Exception as exc:
        logger.error("Command failed: %s", exc)
        print(f"\n  ✘ Error: {exc}")
        sys.exit(1)