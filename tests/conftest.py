"""
Pytest configuration and shared fixtures.

Creates a temporary in-memory SQLite database for every test session
so tests never touch the real database.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.models import Base


@pytest.fixture(scope="session")
def engine():
    """Create an in-memory SQLite engine shared across all tests."""
    eng = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=eng)
    return eng


@pytest.fixture()
def session(engine):
    """
    Provide a fresh SQLAlchemy session for each test.
    Rolls back any changes after the test so tests don't leak state.
    """
    connection = engine.connect()
    transaction = connection.begin()
    _Session = sessionmaker(bind=connection)
    sess = _Session()

    yield sess

    sess.close()
    transaction.rollback()
    connection.close()