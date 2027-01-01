"""Pytest configuration ensuring isolated database state for every test run."""

import os
import sys
import tempfile

# Point tests at an isolated temporary SQLite database before app modules import Settings/engine
_test_db_fd, _test_db_path = tempfile.mkstemp(prefix="smart_agri_test_", suffix=".db")
os.close(_test_db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_path}"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_db():
    """Remove temporary test SQLite database after test session completes."""
    yield
    try:
        from app.database.db import engine

        engine.dispose()
        if os.path.exists(_test_db_path):
            os.remove(_test_db_path)
    except OSError:
        pass
