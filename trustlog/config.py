"""Configuration from environment variables (12-factor style). Defaults run locally with SQLite."""
import os
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    database_url: str = field(default_factory=lambda: os.environ.get(
        "TRUSTLOG_DATABASE_URL", f"sqlite:///{REPO_ROOT / 'var' / 'trustlog.db'}"))
    storage_dir: Path = field(default_factory=lambda: Path(os.environ.get(
        "TRUSTLOG_STORAGE_DIR", str(REPO_ROOT / "var" / "objects"))))
    # Confidence threshold tau (FR-04 / BR-03). Placeholder 0.5 until the PoC calibrates it.
    confidence_threshold: float = field(default_factory=lambda: float(os.environ.get(
        "TRUSTLOG_CONFIDENCE_THRESHOLD", "0.5")))
    # stub | oracle | trocr  (ADR-02: recognizer behind a port)
    recognizer: str = field(default_factory=lambda: os.environ.get("TRUSTLOG_RECOGNIZER", "oracle"))
    trocr_model: str = field(default_factory=lambda: os.environ.get(
        "TRUSTLOG_TROCR_MODEL", "kazars24/trocr-base-handwritten-ru"))
    rules_file: Path = field(default_factory=lambda: Path(os.environ.get(
        "TRUSTLOG_RULES_FILE", str(Path(__file__).parent / "rules" / "rules.yaml"))))
    secret_key: str = field(default_factory=lambda: os.environ.get("TRUSTLOG_SECRET_KEY", "dev-only-change-me"))
    max_upload_mb: int = 20
    allowed_extensions: tuple = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
