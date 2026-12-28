"""
CLI interface with interactive login and command-based execution.

Flow:
    1. App starts → prompts for login/register
    2. User logs in → sees available commands
    3. User types commands until they type 'exit' or 'logout'

Commands (typed after login):
    --list                              View all media
    --search <title>                    Search by title
    --review <media_id> <rating> <comment>   Submit a review
    --bulk-review <file_path>           Submit reviews from file
    --top-rated                         Show top rated media
    --recommend                         Get your recommendations
    --notification <media_id>           Get notifications for media
    --view-reviews <media_id>           View reviews for media
    --my-reviews                        View your reviews
    --update-review <id> <rating> <text>  Update a review
    --delete-review <id>                Delete a review
    --browse                            Browse all media
    --browse-type <type>                Browse by type
    --browse-genre <genre>              Browse by genre
    --add-media                         Add new media (interactive)
    --trending                          View trending media
    --stats                             View statistics
    --clear-cache                       Clear Redis cache
    --help                              Show all commands
    logout                              Logout and return to login
    exit                                Exit application
"""

from __future__ import annotations

import logging
import shlex
import sys
from pathlib import Path
from typing import Optional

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

# ── Session state ─────────────────────────────────────────────────────
current_user_id: Optional[int] = None
current_username: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════
#  Helpers
# ═══════════════════════════════════════════════════════════════════════

def _header(text: str) -> None:
    print(f"\n{'=' * 55}")
    print(f"  {text}")
    print(f"{'=' * 55}")


def _separator() -> None:
    print("-" * 55)


def _read_input(prompt: str) -> str:
    """Read a non-empty string from the user."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("  ⚠ This field cannot be empty.")


def _read_password(prompt: str) -> str:
    """Read a password (visible — no getpass in basic CLI)."""
    while True:
        value = input(prompt).strip()
        if len(value) >= 4:
            return value
        print("  ⚠ Password must be at least 4 characters.")


# ═══════════════════════════════════════════════════════════════════════
#  Phase 1: Authentication
# ═══════════════════════════════════════════════════════════════════════

def show_auth_menu() -> None:
    """Display the login/register prompt."""
    print("""
╔═══════════════════════════════════════════════════════╗
║           Media Review System v1.0                    ║
╠═══════════════════════════════════════════════════════╣
║                                                       ║
║   1. Login                                            ║
║   2. Register                                         ║
║   3. Exit                                             ║
║                                                       ║
╚═══════════════════════════════════════════════════════╝""")


def do_login_interactive() -> bool:
    """
    Prompt the user for email and password.
    Returns True if login succeeded.
    """
    global current_user_id, current_username

    _header("Login")
    email = _read_input("  Email    : ")
    password = _read_input("  Password : ")

    ok, msg, user = user_service.login(email, password)
    print(f"\n  {'✔' if ok else '✘'}  {msg}")

    if ok and user:
        current_user_id = user.id
        current_username = user.username
        return True
    return False


def do_register_interactive() -> bool:
    """
    Prompt the user for registration details.
    Returns True if registration succeeded and user is now logged in.
    """
    global current_user_id, current_username

    _header("Register")
    username = _read_input("  Username : ")
    email = _read_input("  Email    : ")
    password = _read_password("  Password : ")

    ok, msg, user = user_service.register(username, email, password)
    print(f"\n  {'✔' if ok else '✘'}  {msg}")

    if ok and user:
        # Auto-login after registration
        current_user_id = user.id
        current_username = user.username
        print(f"  You are now logged in as '{username}'.")
        return True
    return False


def authenticate() -> bool:
    """
    Run the authentication loop until user logs in, registers, or exits.
    Returns True if authenticated, False if the user chose to exit.
    """
    while True:
        show_auth_menu()
        choice = input("\n  Choose (1/2/3): ").strip()

        if choice == "1":
            if do_login_interactive():
                return True
        elif choice == "2":
            if do_register_interactive():
                return True
        elif choice == "3":
            print("\n  Goodbye! 👋\n")
            return False
        else:
            print("\n  ⚠ Invalid choice. Enter 1, 2, or 3.")


# ═══════════════════════════════════════════════════════════════════════
#  Phase 2: Command handlers
# ═══════════════════════════════════════════════════════════════════════

def cmd_list() -> None:
    """View all media."""
    _header("All Media")
    items = media_service.browse_all()
    if not items:
        print("\n  No media found. Run 'python -m scripts.seed_data' to load sample data.")
        return
    print()
    print(f"  {'ID':<5} {'Title':<30} {'Type':<12} {'Genre':<12} {'Year':<6} {'Rating'}")
    _separator()
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        year_str = str(m.release_year) if m.release_year else "N/A"
        print(f"  {m.id:<5} {m.title:<30} {m.media_type:<12} {m.genre:<12} {year_str:<6} {avg_str}")


def cmd_search(parts: list[str]) -> None:
    """Search media by title."""
    if not parts:
        print("  ✘ Usage: --search <title>")
        return
    title = " ".join(parts)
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


def cmd_review(parts: list[str]) -> None:
    """Submit a single review: --review <media_id> <rating> <comment>"""
    if len(parts) < 2:
        print("  ✘ Usage: --review <media_id> <rating> [comment]")
        print("  Example: --review 1 8.5 Amazing movie")
        return

    try:
        media_id = int(parts[0])
        rating = float(parts[1])
    except ValueError:
        print("  ✘ media_id must be a number and rating must be a number (1-10).")
        return

    comment = " ".join(parts[2:]) if len(parts) > 2 else ""

    media = media_service.get_media(media_id)
    if media is None:
        print(f"  ✘ Media with ID {media_id} not found.")
        return

    print(f"\n  Media   : {media.title}")
    print(f"  Rating  : {rating}")
    print(f"  Comment : {comment or '(none)'}")

    ok, msg, _ = review_service.add_review(
        user_id=current_user_id,
        media_id=media_id,
        rating=rating,
        review_text=comment,
    )
    print(f"\n  {'✔' if ok else '✘'}  {msg}")


def cmd_bulk_review(parts: list[str]) -> None:
    """Submit reviews from a file: --bulk-review <file_path>

    File format (one per line):
        media_id, rating, comment
    Example:
        1, 8.5, Amazing movie
        3, 7.0, Good but slow
    Lines starting with # are skipped.
    """
    if not parts:
        print("  ✘ Usage: --bulk-review <file_path>")
        print("  File format: media_id, rating, comment")
        return

    file_path = Path(parts[0])
    if not file_path.exists():
        print(f"  ✘ File not found: {file_path}")
        return

    _header("Bulk Review")
    print(f"  User: {current_username}")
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
            user_id=current_user_id,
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


def cmd_top_rated() -> None:
    """Show top-rated media."""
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


def cmd_recommend() -> None:
    """Get recommendations for the logged-in user."""
    _header(f"Recommendations for {current_username}")
    recs = recommendation_service.get_recommendations(current_user_id, limit=5)
    if not recs:
        print("\n  No recommendations available. Try reviewing some media first!")
        return
    print()
    for i, m in enumerate(recs, 1):
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "Unrated"
        print(f"  {i}. {m.title} ({m.media_type}) | {m.genre} | {avg_str}")


def cmd_notification(parts: list[str]) -> None:
    """Get notifications for a media item: --notification <media_id>"""
    if not parts:
        print("  ✘ Usage: --notification <media_id>")
        return

    try:
        media_id = int(parts[0])
    except ValueError:
        print("  ✘ media_id must be a number.")
        return

    media = media_service.get_media(media_id)
    if media is None:
        print(f"  ✘ Media with ID {media_id} not found.")
        return

    _header(f"Notifications: {media.title}")
    notifications = notification_service.get_notifications(media_id)
    if not notifications:
        print("\n  No notifications for this media.")
        return
    print()
    for note in notifications:
        print(f"  {note['icon']}  {note['message']}")
    print()


def cmd_view_reviews(parts: list[str]) -> None:
    """View reviews for a media item: --view-reviews <media_id>"""
    if not parts:
        print("  ✘ Usage: --view-reviews <media_id>")
        return

    try:
        media_id = int(parts[0])
    except ValueError:
        print("  ✘ media_id must be a number.")
        return

    media = media_service.get_media(media_id)
    if media is None:
        print(f"  ✘ Media with ID {media_id} not found.")
        return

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


def cmd_my_reviews() -> None:
    """Show all reviews by the logged-in user."""
    _header(f"My Reviews ({current_username})")
    reviews = review_service.get_reviews_by_user(current_user_id)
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


def cmd_update_review(parts: list[str]) -> None:
    """Update a review: --update-review <review_id> <new_rating> [new_text]"""
    if not parts:
        print("  ✘ Usage: --update-review <review_id> <new_rating> [new_text]")
        print("  Example: --update-review 3 9.0 Changed my mind")
        return

    try:
        review_id = int(parts[0])
    except ValueError:
        print("  ✘ review_id must be a number.")
        return

    new_rating = None
    new_text = None

    if len(parts) >= 2:
        try:
            new_rating = float(parts[1])
        except ValueError:
            # If it's not a number, treat everything after ID as text
            new_text = " ".join(parts[1:])

    if new_rating is not None and len(parts) >= 3:
        new_text = " ".join(parts[2:])

    if new_rating is None and new_text is None:
        print("  ✘ Provide a new rating and/or new text.")
        return

    ok, msg = review_service.update_review(
        review_id=review_id,
        user_id=current_user_id,
        rating=new_rating,
        review_text=new_text,
    )
    print(f"\n  {'✔' if ok else '✘'}  {msg}")


def cmd_delete_review(parts: list[str]) -> None:
    """Delete a review: --delete-review <review_id>"""
    if not parts:
        print("  ✘ Usage: --delete-review <review_id>")
        return

    try:
        review_id = int(parts[0])
    except ValueError:
        print("  ✘ review_id must be a number.")
        return

    ok, msg = review_service.delete_review(review_id, current_user_id)
    print(f"\n  {'✔' if ok else '✘'}  {msg}")


def cmd_browse(parts: list[str]) -> None:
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


def cmd_browse_type(parts: list[str]) -> None:
    """Browse by type: --browse-type <movie|web_series|song>"""
    if not parts:
        print("  ✘ Usage: --browse-type <movie|web_series|song>")
        return
    media_type = parts[0].strip().lower()
    _header(f"Browse: {media_type}")
    items = media_service.filter_by_type(media_type)
    if not items:
        print(f"\n  No media found with type '{media_type}'.")
        return
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        print(f"  [{m.id}] {m.title} | {m.genre} | {avg_str}")


def cmd_browse_genre(parts: list[str]) -> None:
    """Browse by genre: --browse-genre <genre>"""
    if not parts:
        genres = media_service.get_distinct_genres()
        print(f"  Available genres: {', '.join(genres)}")
        print("  Usage: --browse-genre <genre>")
        return
    genre = " ".join(parts)
    _header(f"Browse: {genre}")
    items = media_service.filter_by_genre(genre)
    if not items:
        print(f"\n  No media found in genre '{genre}'.")
        return
    for m in items:
        avg = review_service.get_average_rating(m.id)
        avg_str = f"★ {avg:.1f}/10" if avg else "No ratings"
        print(f"  [{m.id}] {m.title} ({m.media_type}) | {avg_str}")


def cmd_add_media() -> None:
    """Add a new media item (interactive prompts)."""
    _header("Add Media")
    title = _read_input("  Title            : ")
    print("  Types: movie, web_series, song")
    media_type = _read_input("  Type             : ").lower()
    genre = _read_input("  Genre            : ")
    description = input("  Description (opt): ").strip()
    year_str = input("  Release year (opt): ").strip()
    year = int(year_str) if year_str.isdigit() else None

    ok, msg, media = media_service.add_media(
        media_type=media_type,
        title=title,
        genre=genre,
        description=description,
        release_year=year,
    )
    print(f"\n  {'✔' if ok else '✘'}  {msg}")
    if ok and media:
        print(f"  Media ID: {media.id}")


def cmd_trending() -> None:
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


def cmd_stats() -> None:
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

    print(f"\n  {'Title':<30} {'Type':<12} {'Avg':<8} {'Reviews'}")
    _separator()
    for s in stats:
        avg_str = f"{s['avg_rating']:.1f}" if s["avg_rating"] else "-"
        print(f"  {s['title']:<30} {s['media_type']:<12} {avg_str:<8} {s['review_count']}")


def cmd_clear_cache() -> None:
    """Clear Redis cache."""
    if cache.clear_all():
        print("  ✔ Cache cleared.")
    else:
        print("  ⚠ Cache not available or already empty.")


def cmd_help() -> None:
    """Show all available commands."""
    print("""
╔═══════════════════════════════════════════════════════════════════════╗
║                       Available Commands                             ║
╠═══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  MEDIA                                                               ║
║    --list                           View all media                   ║
║    --search <title>                 Search by title                  ║
║    --browse                         Browse all media                 ║
║    --browse-type <type>             Filter: movie, web_series, song  ║
║    --browse-genre <genre>           Filter by genre                  ║
║    --add-media                      Add new media (interactive)      ║
║                                                                      ║
║  REVIEWS                                                             ║
║    --review <id> <rating> <text>    Submit a review                  ║
║    --bulk-review <file>             Reviews from file                ║
║    --view-reviews <media_id>        See reviews for media            ║
║    --my-reviews                     See your reviews                 ║
║    --update-review <id> <r> <text>  Update your review              ║
║    --delete-review <id>             Delete your review               ║
║                                                                      ║
║  DISCOVERY                                                           ║
║    --top-rated                      Highest rated media              ║
║    --trending                       Most reviewed media              ║
║    --recommend                      Your recommendations            ║
║    --notification <media_id>        Activity on a media item         ║
║    --stats                          Overall statistics               ║
║                                                                      ║
║  SESSION                                                             ║
║    --clear-cache                    Flush Redis cache                ║
║    --help                           Show this help                   ║
║    logout                           Logout                           ║
║    exit                             Exit application                 ║
║                                                                      ║
╚═══════════════════════════════════════════════════════════════════════╝
    """)


# ═══════════════════════════════════════════════════════════════════════
#  Command router
# ═══════════════════════════════════════════════════════════════════════

# Maps command name → (handler_function, takes_arguments)
COMMANDS: dict[str, tuple] = {
    "--list":           (cmd_list,           False),
    "--search":         (cmd_search,         True),
    "--review":         (cmd_review,         True),
    "--bulk-review":    (cmd_bulk_review,    True),
    "--top-rated":      (cmd_top_rated,      False),
    "--recommend":      (cmd_recommend,      False),
    "--notification":   (cmd_notification,   True),
    "--view-reviews":   (cmd_view_reviews,   True),
    "--my-reviews":     (cmd_my_reviews,     False),
    "--update-review":  (cmd_update_review,  True),
    "--delete-review":  (cmd_delete_review,  True),
    "--browse":         (cmd_browse,         False),
    "--browse-type":    (cmd_browse_type,    True),
    "--browse-genre":   (cmd_browse_genre,   True),
    "--add-media":      (cmd_add_media,      False),
    "--trending":       (cmd_trending,       False),
    "--stats":          (cmd_stats,          False),
    "--clear-cache":    (cmd_clear_cache,    False),
    "--help":           (cmd_help,           False),
}


def process_command(raw_input: str) -> bool:
    """
    Parse and execute a single command.
    Returns False if the user wants to logout or exit.
    """
    raw_input = raw_input.strip()
    if not raw_input:
        return True

    # Handle special commands
    if raw_input.lower() == "exit":
        print("\n  Goodbye! 👋\n")
        sys.exit(0)

    if raw_input.lower() == "logout":
        return False

    # Parse the input using shlex to handle quoted strings
    try:
        tokens = shlex.split(raw_input)
    except ValueError:
        tokens = raw_input.split()

    if not tokens:
        return True

    command = tokens[0].lower()
    arguments = tokens[1:]

    if command in COMMANDS:
        handler, takes_args = COMMANDS[command]
        try:
            if takes_args:
                handler(arguments)
            else:
                handler()
        except KeyboardInterrupt:
            print("\n  Action cancelled.")
        except Exception as exc:
            logger.error("Command error: %s", exc)
            print(f"\n  ✘ Error: {exc}")
    else:
        print(f"\n  ✘ Unknown command: '{command}'")
        print("  Type --help to see available commands.")

    return True


# ═══════════════════════════════════════════════════════════════════════
#  Main loop
# ═══════════════════════════════════════════════════════════════════════

def command_loop() -> None:
    """
    The main command loop — runs after the user is authenticated.
    Keeps prompting for commands until the user types 'logout' or 'exit'.
    """
    print(f"\n  ✔ Logged in as: {current_username} (ID: {current_user_id})")
    print("  Type --help to see all commands, 'logout' to switch user, 'exit' to quit.\n")

    while True:
        try:
            raw = input(f"  [{current_username}] > ")
            should_continue = process_command(raw)
            if not should_continue:
                print(f"\n  Logged out from '{current_username}'.\n")
                return
        except KeyboardInterrupt:
            print("\n  Type 'exit' to quit or 'logout' to switch user.")
        except EOFError:
            print("\n  Goodbye! 👋\n")
            sys.exit(0)


def run_cli() -> None:
    """
    Main entry point for the CLI.

    Phase 1: Authenticate (login or register)
    Phase 2: Accept commands in a loop
    Repeat Phase 1 on logout
    """
    global current_user_id, current_username

    print("\n  🎬 Welcome to the Media Review System!")

    while True:
        # Phase 1: Authentication
        current_user_id = None
        current_username = None

        if not authenticate():
            break  # User chose to exit

        # Phase 2: Command loop
        command_loop()