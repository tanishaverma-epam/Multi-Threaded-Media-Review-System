"""
Service package — business logic layer.

Services orchestrate operations: they validate input, call repositories,
interact with the cache, and return results.  Services never execute raw
SQL — that's the repository's job.
"""