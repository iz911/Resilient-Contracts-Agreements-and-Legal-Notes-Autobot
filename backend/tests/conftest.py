"""Pytest configuration and test database isolation.

CRITICAL: Ensures all automated tests run against an isolated SQLite test database
(test_app.db), preventing tests from dropping or wiping the user's active
development database (app.db).
"""
import os
from pathlib import Path

# Set DATABASE_URL to an isolated test database BEFORE app modules are loaded
TEST_DB_PATH = (Path(__file__).resolve().parents[1] / "data" / "test_app.db").resolve()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

# Tests never use the network: ignore any OpenCourt key in the developer's .env.
os.environ["OPENCOURT_API_KEY"] = ""
os.environ["CITATOR_PROVIDER"] = "opencourt"

from app.config import get_settings
get_settings.cache_clear()
