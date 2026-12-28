<<<<<<< HEAD
# 🎬 Media Review System

A CLI-based application for reviewing and discovering movies, web series, and songs. Built with Python, SQLAlchemy, SQLite, Redis, and clean architecture principles.

![Architecture](images/20261224T072011.043827Z.png)

---

## 📋 What Is This?

This is a command-line application where users can:
- **Register** and **log in**
- **Browse** movies, web series, and songs
- **Search** by title, genre, or media type
- **Submit reviews** with ratings (1-10) and written text
- **Update or delete** their reviews
- **See what's trending** and **top rated**
- **Get personalised recommendations** based on their taste

It's built as a learning project to demonstrate real backend engineering concepts: layered architecture, design patterns, caching, concurrency, and proper database design.

---

## 🤔 Why Build This?

If you're learning Python backend development, you've probably built a few scripts and maybe a REST API. But understanding how production software is *structured* — how to separate concerns, cache data, handle concurrency safely, and use design patterns — is a different skill.

This project packs all of those concepts into one working application that you can run on your own machine, read through, and modify.

---

## ✨ Features

| Feature | Description |
|---|---|
| User Management | Register, login, view users. Passwords are hashed with bcrypt. |
| Media Management | Add and browse movies, web series, and songs. Search by title, filter by genre or type. |
| Review System | Submit ratings (1-10) with text. Update or delete your reviews. One review per user per media. |
| Ratings & Stats | Average ratings, top/bottom rated, review counts. Stats computed concurrently. |
| Recommendations | Personalised suggestions based on genre preferences and community ratings. |
| Redis Caching | Frequently accessed data is cached. App works fine without Redis. |
| Multithreading | Statistics for multiple media items are computed in parallel. |
| Design Patterns | Factory, Strategy, Singleton, and Repository patterns — used where they make sense. |

---

## 🛠 Technology Stack

| Technology | Why It's Used |
|---|---|
| **Python 3.11+** | Core language |
| **SQLite** | Lightweight relational database — no server needed |
| **SQLAlchemy 2.x** | ORM for clean, Pythonic database operations |
| **Redis** | In-memory cache for fast repeated reads |
| **bcrypt** | Secure password hashing |
| **ThreadPoolExecutor** | Concurrent I/O-bound tasks |
| **pytest** | Automated testing |
| **python-dotenv** | Load configuration from `.env` files |

---

## 📁 Project Structure

```
media-review-system/
│
├── app/                          # Main application code
│   ├── __init__.py
│   ├── main.py                   # Bootstrap: init DB, start CLI
│   ├── cli.py                    # Interactive menu-driven interface
│   │
│   ├── config/
│   │   └── settings.py           # Configuration from env vars
│   │
│   ├── database/
│   │   ├── connection.py         # SQLAlchemy engine & session factory
│   │   └── models.py             # ORM models: User, Media, Review
│   │
│   ├── repositories/             # Data access layer (SQL queries live here)
│   │   ├── user_repository.py
│   │   ├── media_repository.py
│   │   └── review_repository.py
│   │
│   ├── services/                 # Business logic layer
│   │   ├── user_service.py       # Registration, login
│   │   ├── media_service.py      # Add, browse, search media
│   │   ├── review_service.py     # Submit, update, delete reviews
│   │   ├── recommendation_service.py  # Personalised recommendations
│   │   └── statistics_service.py      # Ratings, trending, rankings
│   │
│   ├── patterns/                 # Design pattern implementations
│   │   ├── media_factory.py      # Factory: create media objects
│   │   ├── recommendation_strategy.py  # Strategy: swappable algorithms
│   │   └── cache_singleton.py    # Singleton: one Redis connection
│   │
│   ├── cache/
│   │   └── redis_cache.py        # Cache-aside with Redis
│   │
│   └── concurrency/
│       └── task_executor.py      # ThreadPoolExecutor wrapper
│
├── tests/                        # Automated tests
│   ├── conftest.py               # Shared fixtures (in-memory DB)
│   ├── test_users.py
│   ├── test_media.py
│   ├── test_reviews.py
│   ├── test_recommendations.py
│   └── test_cache.py
│
├── scripts/
│   └── seed_data.py              # Load sample data
│
├── docs/
│   ├── architecture.md           # Detailed architecture docs
│   └── database_design.md        # ER diagrams and schema docs
│
├── .env.example                  # Sample environment variables
├── .gitignore
├── requirements.txt
├── setup.py
├── README.md
└── run.py                        # Entry point: `python run.py`
```

---

## 🏗 Architecture

```mermaid
graph TD
    CLI[CLI Layer - cli.py] --> Services[Service Layer]
    Services --> Repos[Repository Layer]
    Services --> Cache[Redis Cache]
    Repos --> DB[SQLAlchemy + SQLite]
    Services --> Executor[ThreadPoolExecutor]
    Executor --> Repos
    
    subgraph Patterns
        Factory[Media Factory]
        Strategy[Recommendation Strategies]
        Singleton[Cache Singleton]
    end
    
    Services --> Factory
    Services --> Strategy
    Cache --> Singleton
```

**How it flows:**
1. The **CLI** shows menus and reads input from the user
2. It calls the appropriate **Service** (e.g., `review_service.add_review(...)`)
3. The **Service** validates business rules, then calls a **Repository**
4. The **Repository** runs the SQLAlchemy query against **SQLite**
5. For frequently read data, the Service checks **Redis** first (cache-aside)
6. For parallel work, the Service uses the **TaskExecutor** (each thread gets its own DB session)

---

## 🎯 Design Patterns Explained

### Repository Pattern
**Where:** `app/repositories/`
**What it does:** Keeps all database queries in one place. Services never write SQL — they call repository methods like `repo.get_by_id(session, 42)`.
**Why it matters:** If you switch from SQLite to PostgreSQL, you only change the connection string. If you need to optimise a query, you change it in one file.

### Factory Pattern
**Where:** `app/patterns/media_factory.py`
**What it does:** Creates `Media` objects with validation. Instead of `Media(media_type="movie", ...)` scattered everywhere, you call `MediaFactory.create("movie", ...)` which validates the type, strips whitespace, and returns a clean object.
**Why it matters:** If you add a "podcast" type later, you update the factory — not every file that creates media.

### Strategy Pattern
**Where:** `app/patterns/recommendation_strategy.py`
**What it does:** Each recommendation algorithm (genre-based, highly-rated, trending) is a separate class. The `RecommendationService` can use any combination.
**Why it matters:** You can add a new recommendation algorithm without touching existing code. Just create a new strategy class and plug it in.

### Singleton Pattern
**Where:** `app/patterns/cache_singleton.py`
**What it does:** Ensures there's only one Redis connection pool for the entire application, no matter how many times you create a `CacheClient`.
**Why it matters:** Multiple Redis connections waste resources and can cause issues. The singleton guarantees one shared connection.

---

## 🔄 Recommendation Algorithm

The recommendation engine combines two strategies:

1. **Genre-Based:** Looks at genres the user has rated highly (average ≥ 6/10), then finds unreviewed media in those genres, sorted by community rating.

2. **Highly-Rated Fallback:** If genre-based recommendations are insufficient (e.g., new users), it recommends the highest-rated media the user hasn't seen.

**Steps:**
1. Find the user's favourite genres (genres where their average rating ≥ 6)
2. Find unreviewed media in those genres
3. Sort by community average rating
4. If not enough results, fill with highest-rated unreviewed media from any genre
5. Remove duplicates and return top N

This is simple but effective. No machine learning required.

---

## ⚡ Redis Caching

**Strategy:** Cache-aside (also called "lazy loading")

- **Read:** Check cache → if found (HIT), return it → if not (MISS), query DB, store in cache, return
- **Write:** When data changes (new review, etc.), delete the relevant cache keys so the next read refreshes from DB
- **TTL:** Every cache entry expires after 300 seconds (configurable)

**What's cached:**
- Individual media details
- All media list
- Average ratings
- Top-rated media
- Trending media
- Recommendation results per user

**If Redis is down:** The app prints a warning and continues. Every cache read returns `None` (cache miss), so the app always falls back to the database.

---

## 🧵 Multithreading

**Where:** `StatisticsService.get_all_media_stats()`

**What happens:** When you view statistics, the system needs to compute average rating and review count for every media item. Instead of doing this one-by-one, it fans out the work across multiple threads.

**Why it's safe:** Each thread creates its own SQLAlchemy session. Sessions are never shared. The `TaskExecutor` collects results after all threads finish.

**Why not use it everywhere?** Threading adds overhead. For a single DB query (like "get user by ID"), threading would actually be *slower*. It only helps when you have many independent I/O operations to run in parallel.

---

## 🚀 Installation & Setup (Windows PowerShell)

### Prerequisites
- Python 3.11 or higher
- pip
- (Optional) Redis server

### Step 1: Clone or extract the project
```powershell
cd C:\Projects  # or wherever you want
# If you downloaded a ZIP:
Expand-Archive media-review-system.zip -DestinationPath .
cd media-review-system
```

### Step 2: Create a virtual environment
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If you get an execution policy error:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 3: Install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

### Step 4: (Optional) Configure environment
```powershell
Copy-Item .env.example .env
# Edit .env if needed (defaults work fine)
```

### Step 5: (Optional) Install Redis
If you want caching:
- **Windows:** Download from https://github.com/microsoftarchive/redis/releases or use WSL
- **WSL/Linux:** `sudo apt install redis-server && sudo service redis-server start`

**Don't have Redis? No problem.** The app runs without it — you'll see a warning, and all data comes from the database.

### Step 6: Seed sample data (optional but recommended)
```powershell
python -m scripts.seed_data
```

### Step 7: Run the application
```powershell
python run.py
```

### Step 8: Run tests
```powershell
python -m pytest -v
```

---

## 🎮 Example CLI Workflow

```
========================================
  Media Review System
========================================
  Logged in as: Not logged in
----------------------------------------
   1. Register User
   2. Login
   ...

  Enter choice: 1

==================================================
  Register
==================================================
  Username : tanisha
  Email    : tanisha@example.com
  Password : mypassword

  ✔  Registration successful!

  Enter choice: 2

==================================================
  Login
==================================================
  Email    : tanisha@example.com
  Password : mypassword

  ✔  Welcome back, tanisha!

  Enter choice: 3

==================================================
  Browse Media
==================================================
  1. All media
  2. Filter by type (movie / web_series / song)
  3. Filter by genre
  Choice: 1

  [1] Inception (movie) | Sci-Fi | 9.0/10
  [2] The Shawshank Redemption (movie) | Drama | 9.5/10
  ...

  Enter choice: 6

==================================================
  Submit Review
==================================================
  Media ID: 1
  Reviewing: Inception
  Rating (1-10): 9.5
  Review text (optional): Mind-blowing concept and execution!

  ✔  Review submitted successfully!

  Enter choice: 11

==================================================
  Recommendations for You
==================================================

  1. Interstellar (movie) | Sci-Fi
  2. Dark (web_series) | Sci-Fi
  3. Stranger Things (web_series) | Sci-Fi
```

---

## 🔧 Git Setup

### Initialise the repository
```bash
cd media-review-system
git init
git add .
git commit -m "Initial project setup: CLI-based Media Review System"
```

### Push to GitHub
```bash
# Create a new repository on GitHub (don't initialise with README)
git remote add origin https://github.com/tanishaverma-epam/Multi-Threaded-Media-Review-System.git
git branch -M main
git push -u origin main
```

### Common Git commands
```bash
git status                    # See what's changed
git add .                     # Stage all changes
git commit -m "Add feature"   # Commit with a message
git log --oneline             # View commit history
git diff                      # See unstaged changes
```

---
=======
# Multi-Threaded-Media-Review-System
Develop a CLI-based Media Review System that allows users to review movies, web shows, and songs, store ratings, and retrieve recommendations. This project will test Git, Python, SQL, Caching, Multithreading, and Design Patterns.
>>>>>>> 196549f68bb171d18cbf20715c2a4ae241632450
