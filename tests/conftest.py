import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from trustlog.config import Config  # noqa: E402


import os  # noqa: E402

TEST_DB = os.environ.get("TRUSTLOG_TEST_DATABASE_URL")  # e.g. postgresql+psycopg://user@host:5432/db


def fresh_db_url(tmp_path, name="test"):
    """SQLite file per test by default; with TRUSTLOG_TEST_DATABASE_URL, the same PostgreSQL database
    with all tables dropped first, so every test starts from an empty schema."""
    if not TEST_DB:
        return f"sqlite:///{tmp_path / (name + '.db')}"
    from sqlalchemy import create_engine
    from trustlog.db import Base
    eng = create_engine(TEST_DB)
    Base.metadata.drop_all(eng)
    eng.dispose()
    return TEST_DB


@pytest.fixture
def db_url(tmp_path):
    return fresh_db_url(tmp_path)


@pytest.fixture
def cfg(tmp_path, db_url):
    c = Config()
    c.database_url = db_url
    c.storage_dir = tmp_path / "objects"
    c.confidence_threshold = 0.5
    c.secret_key = "test"
    return c


@pytest.fixture
def fragment_bytes():
    return (ROOT / "dataset" / "images" / "crop21.jpg").read_bytes()
