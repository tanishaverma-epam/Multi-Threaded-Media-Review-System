"""
Design patterns used throughout the application.

- Factory Pattern  → media_factory.py    (create media objects)
- Strategy Pattern → recommendation_strategy.py  (swappable recommendation algorithms)
- Singleton Pattern → cache_singleton.py  (single Redis client instance)
- Repository Pattern → see app/repositories/   (separate DB access from logic)
"""