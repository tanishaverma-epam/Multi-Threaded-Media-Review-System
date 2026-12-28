# Architecture Documentation

## Overview

The Media Review System follows a **layered architecture** that separates concerns into distinct layers. Each layer has a single responsibility, and layers communicate through well-defined interfaces.

```
  ┌────────────────────────────┐
  │      CLI Layer (cli.py)    │  ← User interacts here
  └────────────┬───────────────┘
               │
  ┌────────────▼───────────────┐
  │    Service Layer           │  ← Business logic lives here
  │  (user, media, review,    │
  │   recommendation, stats)  │
  └──────┬──────────┬─────────┘
         │          │
  ┌──────▼──────┐ ┌─▼──────────┐
  │ Repository  │ │ Cache      │  ← Data access    │ Redis
  │   Layer     │ │ (Redis)    │
  └──────┬──────┘ └────────────┘
         │
  ┌──────▼──────────────────────┐
  │   Database (SQLAlchemy +    │  ← Persistent storage
  │        SQLite)              │
  └─────────────────────────────┘
```

## Layer Responsibilities

### CLI Layer (`app/cli.py`)
- Displays menus and prompts
- Reads and validates user input
- Calls the appropriate service method
- Displays results to the user
- Tracks login session state

The CLI never touches the database or cache directly.

### Service Layer (`app/services/`)
- Contains all business logic
- Validates business rules (e.g. "rating must be 1-10")
- Orchestrates calls between repositories and cache
- Manages database sessions (open, use, close)
- Each service focuses on one domain: users, media, reviews, recommendations, or statistics

### Repository Layer (`app/repositories/`)
- The **only** place where SQLAlchemy queries are written
- Accepts a `Session` from the caller (service)
- Returns ORM model instances or aggregated results
- Has no knowledge of caching, CLI, or business rules

This separation means you can swap out SQLite for PostgreSQL by changing just the connection string — repositories don't care.

### Cache Layer (`app/cache/`)
- Uses Redis for caching frequently accessed data
- Implements the **cache-aside** strategy
- Degrades gracefully — if Redis is down, the app still works via direct DB queries
- Uses JSON serialisation for cached values
- TTL ensures stale data expires automatically

### Database Layer (`app/database/`)
- `connection.py` — creates the SQLAlchemy engine and session factory
- `models.py` — defines ORM models (User, Media, Review)
- Uses SQLite as the persistent store

### Patterns Layer (`app/patterns/`)
- `media_factory.py` — Factory Pattern for creating media objects
- `recommendation_strategy.py` — Strategy Pattern for recommendation algorithms
- `cache_singleton.py` — Singleton Pattern for the Redis connection

### Concurrency Layer (`app/concurrency/`)
- `task_executor.py` — wraps `ThreadPoolExecutor`
- Used by `StatisticsService` to compute stats for many media items in parallel
- Each task gets its own database session (thread-safe)

## Flow Diagrams

### Review Submission Flow

```mermaid
sequenceDiagram
    participant U as User (CLI)
    participant S as ReviewService
    participant R as ReviewRepository
    participant C as RedisCache
    participant DB as SQLite

    U->>S: add_review(user_id, media_id, rating, text)
    S->>S: Validate rating (1-10)
    S->>R: get_by_user_and_media(session, user_id, media_id)
    R->>DB: SELECT ... WHERE user_id=? AND media_id=?
    DB-->>R: None (no duplicate)
    R-->>S: None
    S->>R: create(session, review)
    R->>DB: INSERT INTO reviews ...
    DB-->>R: review with id
    R-->>S: Review object
    S->>C: invalidate avg_rating, top_rated, trending caches
    S-->>U: (True, "Review submitted successfully!", review)
```

### Recommendation Retrieval Flow

```mermaid
sequenceDiagram
    participant U as User (CLI)
    participant RS as RecommendationService
    participant C as RedisCache
    participant GS as GenreBasedStrategy
    participant HS as HighlyRatedStrategy
    participant DB as SQLite

    U->>RS: get_recommendations(user_id)
    RS->>C: get("user:recommendations:{user_id}")
    alt Cache Hit
        C-->>RS: cached list of media
        RS-->>U: recommendations
    else Cache Miss
        C-->>RS: None
        RS->>GS: recommend(session, user_id)
        GS->>DB: query genre preferences + unreviewed media
        DB-->>GS: media list
        GS-->>RS: genre-based results
        RS->>HS: recommend(session, user_id)
        HS->>DB: query highest-rated unreviewed media
        DB-->>HS: media list
        HS-->>RS: highly-rated results
        RS->>RS: merge + deduplicate
        RS->>C: cache results
        RS-->>U: recommendations
    end
```

### Cache-Aside Flow

```mermaid
flowchart TD
    A[Application needs data] --> B{Is it in cache?}
    B -->|Yes - Cache Hit| C[Return cached data]
    B -->|No - Cache Miss| D[Query database]
    D --> E[Store result in cache with TTL]
    E --> F[Return data]
    G[Data is modified] --> H[Invalidate relevant cache keys]
    H --> I[Next read will trigger cache miss and refresh]
```

## How Concurrency Works

The `StatisticsService` uses `TaskExecutor` (which wraps `ThreadPoolExecutor`) to compute stats for multiple media items concurrently. Here's why this helps:

1. Computing stats for media item #1 is independent of computing stats for media item #2
2. Each computation involves a database read (I/O-bound)
3. Python threads can execute I/O operations in parallel despite the GIL
4. Each thread creates its own SQLAlchemy session — no shared state

```python
# Each of these runs in its own thread with its own session:
results = executor.run_tasks_for_items(
    media_ids,
    self._compute_single_media_stats,  # creates own session internally
)
```

## How Design Patterns Connect

```
CLI
 │
 ├──▶ MediaService ──▶ MediaFactory (creates validated Media objects)
 │         │
 │         └──▶ MediaRepository ──▶ SQLAlchemy ──▶ SQLite
 │
 ├──▶ RecommendationService
 │         │
 │         ├──▶ GenreBasedStrategy ──▶ SQLAlchemy queries
 │         ├──▶ HighlyRatedStrategy ──▶ SQLAlchemy queries
 │         └──▶ RedisCache (Singleton client) ──▶ Redis
 │
 └──▶ StatisticsService ──▶ TaskExecutor (ThreadPoolExecutor)
                                │
                                └──▶ multiple threads, each with own Session
```