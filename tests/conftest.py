import os

import psycopg
import pytest

TEST_DB = os.environ.get("TEST_DATABASE_URL", "postgresql://rag:rag@localhost:5432/rag_test")

os.environ.update({
    "DATABASE_URL": TEST_DB,
    "EMBED_PROVIDER": "hash",
    "EMBED_MODEL": "hash-test",
    "EMBED_DIM": "512",
    "LLM_PROVIDER": "extractive",
    "CONFLUENCE_SPACES": "HR,ENG,IT,SALES",
    "DEBOUNCE_SECONDS": "0",
    "MIN_VECTOR_SIMILARITY": "0.05",
    "API_KEYS": "test-key",
    "ADMIN_TOKEN": "admin-token",
    "WEBHOOK_SECRET": "hook-secret",
    "RECONCILE_CHECK_RESTRICTIONS": "true",
})


@pytest.fixture()
def clean_db():
    """Fresh schema for each test that needs the database."""
    from rag import db
    from rag.config import get_settings

    get_settings.cache_clear()
    db.close_pool()
    with psycopg.connect(TEST_DB, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
    db.migrate()
    yield
    db.close_pool()
