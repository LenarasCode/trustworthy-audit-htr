import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from trustlog.config import Config  # noqa: E402


@pytest.fixture
def cfg(tmp_path):
    c = Config()
    c.database_url = f"sqlite:///{tmp_path / 'test.db'}"
    c.storage_dir = tmp_path / "objects"
    c.confidence_threshold = 0.5
    c.secret_key = "test"
    return c


@pytest.fixture
def fragment_bytes():
    return (ROOT / "dataset" / "images" / "crop21.jpg").read_bytes()
