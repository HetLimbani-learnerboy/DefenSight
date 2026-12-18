"""Database checks are opt-in and refuse non-test databases."""
import os
from urllib.parse import urlparse

import pytest
from sqlalchemy import create_engine, text
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.session import reset_engine_for_tests
from app.main import app


def test_postgres_selection_fails_clearly_without_database_url(monkeypatch):
    monkeypatch.setattr(settings, "storage_mode", "postgres")
    monkeypatch.setattr(settings, "database_url", "")
    reset_engine_for_tests()
    try:
        response = TestClient(app).get("/health")
        assert response.status_code == 503
        assert "DATABASE_URL is required" in response.json()["detail"]
    finally:
        reset_engine_for_tests()


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="Set TEST_DATABASE_URL to an isolated PostgreSQL test database")
def test_test_database_connection_only():
    url = os.environ["TEST_DATABASE_URL"]
    parsed = urlparse(url)
    database = parsed.path.rsplit("/", 1)[-1].lower()
    assert "test" in database, "TEST_DATABASE_URL database name must include 'test'."
    live_url = os.getenv("DATABASE_URL")
    assert live_url, "Export DATABASE_URL as a second safety check before enabling database tests."
    configured = urlparse(live_url)
    assert (parsed.hostname, parsed.port, database) != (configured.hostname, configured.port, configured.path.rsplit("/", 1)[-1].lower()), \
        "Refusing to run a database test against DATABASE_URL."
    engine = create_engine(url.replace("postgresql://", "postgresql+psycopg://", 1), pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        engine.dispose()
