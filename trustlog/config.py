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
    # Confidence threshold tau (FR-04 / BR-03). Default 1.0 = every line goes to a person:
    # PoC-1 showed the zero-shot model is over-confident (ECE 0.63; no tau gives precision >= 0.80).
    # Lower it only with a calibrated model that meets precision >= 0.80 on the development set (PB-14).
    confidence_threshold: float = field(default_factory=lambda: float(os.environ.get(
        "TRUSTLOG_CONFIDENCE_THRESHOLD", "1.0")))
    # stub | oracle | trocr  (ADR-02: recognizer behind a port)
    recognizer: str = field(default_factory=lambda: os.environ.get("TRUSTLOG_RECOGNIZER", "oracle"))
    trocr_model: str = field(default_factory=lambda: os.environ.get(
        "TRUSTLOG_TROCR_MODEL", "kazars24/trocr-base-handwritten-ru"))
    # S-04: pinned model revision (commit of kazars24/trocr-base-handwritten-ru used in PoC-1)
    trocr_revision: str = field(default_factory=lambda: os.environ.get(
        "TRUSTLOG_TROCR_REVISION", "5342fbb29ec56eb677f553738c2fcc2befd6b0ab"))
    trocr_quantize: bool = field(default_factory=lambda: os.environ.get("TRUSTLOG_TROCR_INT8", "0") == "1")
    trocr_max_new_tokens: int = field(
        default_factory=lambda: int(os.environ.get("TRUSTLOG_TROCR_MAX_NEW_TOKENS", "40")))
    rules_file: Path = field(default_factory=lambda: Path(os.environ.get(
        "TRUSTLOG_RULES_FILE", str(Path(__file__).parent / "rules" / "rules.yaml"))))
    calibration_file: Path = field(default_factory=lambda: Path(os.environ.get(
        "TRUSTLOG_CALIBRATION_FILE", str(REPO_ROOT / "results" / "calibration.json"))))
    # inline (in the request) | celery (Redis broker, separate worker process)
    job_runner: str = field(default_factory=lambda: os.environ.get("TRUSTLOG_JOB_RUNNER", "inline"))
    broker_url: str = field(default_factory=lambda: os.environ.get("TRUSTLOG_BROKER_URL", "redis://localhost:6379/0"))
    # S-02: no published default; if unset, create_app() generates a random key and logs a warning
    secret_key: str | None = field(default_factory=lambda: os.environ.get("TRUSTLOG_SECRET_KEY"))
    cookie_secure: bool = field(default_factory=lambda: os.environ.get("TRUSTLOG_COOKIE_SECURE", "0") == "1")
    max_upload_mb: int = 20
    allowed_extensions: tuple = (".jpg", ".jpeg", ".png", ".tif", ".tiff")
