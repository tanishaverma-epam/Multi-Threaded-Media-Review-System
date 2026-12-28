"""
Repository package — data-access layer.

Repositories are the ONLY place where SQLAlchemy queries live.
Services call repositories; repositories call the database.
This keeps business logic completely separate from SQL.
"""