"""AT-13 / AT-25 (PB-12): asynchronous processing through Celery.

AT-25a runs always with Celery's eager mode (no broker). AT-13 runs the real path, Redis broker plus a worker
thread, when TRUSTLOG_TEST_BROKER_URL is set (CI service container, or a local redis-server)."""
import io
import os
import time

import pytest

from trustlog import jobs
from trustlog.web import create_app, create_user

BROKER = os.environ.get("TRUSTLOG_TEST_BROKER_URL")


def _app(cfg, monkeypatch, broker):
    cfg.job_runner, cfg.broker_url, cfg.confidence_threshold = "celery", broker, 0.5
    # the worker builds its own context from the environment, exactly as a separate process would
    monkeypatch.setenv("TRUSTLOG_DATABASE_URL", cfg.database_url)
    monkeypatch.setenv("TRUSTLOG_STORAGE_DIR", str(cfg.storage_dir))
    monkeypatch.setenv("TRUSTLOG_CONFIDENCE_THRESHOLD", "0.5")
    monkeypatch.setenv("TRUSTLOG_RECOGNIZER", "oracle")
    jobs._worker_context.cache_clear()
    for name, role in [("clerk1", "clerk")]:
        create_user(cfg, name, role, "pw-" + name)
    app = create_app(cfg)
    c = app.test_client()
    c.post("/login", data={"username": "clerk1", "password": "pw-clerk1"})
    return c


def _upload(c):
    from conftest import ROOT
    data = (ROOT / "dataset" / "images" / "crop12.jpg").read_bytes()
    tok = c.get("/api/csrf").get_json()["csrf_token"]
    return c.post("/api/documents", data={"file": (io.BytesIO(data), "crop12.jpg"), "fragment_id": "crop12"},
                  headers={"X-CSRF-Token": tok}, content_type="multipart/form-data")


def test_AT25_eager_celery_path_processes_document(cfg, monkeypatch):
    c = _app(cfg, monkeypatch, "eager")
    r = _upload(c)
    assert r.status_code == 202 and r.get_json()["status"] == "queued"
    doc = c.get(f"/api/documents/{r.get_json()['document_id']}").get_json()
    assert doc["status"] == "done" and len(doc["pages"][0]["lines"]) == 16


@pytest.mark.skipif(not BROKER, reason="set TRUSTLOG_TEST_BROKER_URL to run against a real Redis broker")
def test_AT13_upload_acknowledged_fast_and_worker_finishes(cfg, monkeypatch):
    from celery.contrib.testing.worker import start_worker
    c = _app(cfg, monkeypatch, BROKER)
    with start_worker(jobs.celery_app, pool="solo", perform_ping_check=False, shutdown_timeout=10):
        t0 = time.perf_counter()
        r = _upload(c)
        ack = time.perf_counter() - t0
        assert r.status_code == 202 and ack < 1.0          # NFR-01: acknowledgement within 1 s
        doc_id = r.get_json()["document_id"]
        for _ in range(100):
            doc = c.get(f"/api/documents/{doc_id}").get_json()
            if doc["status"] in ("done", "failed"):
                break
            time.sleep(0.1)
    assert doc["status"] == "done", doc
    assert len(doc["pages"][0]["lines"]) == 16


def test_AT26_broker_down_gives_503_and_failed_document(cfg, monkeypatch):
    """Regression for review finding F-1 (PR #57)."""
    c = _app(cfg, monkeypatch, "redis://localhost:6399/0")   # nothing listens on this port
    r = _upload(c)
    assert r.status_code == 503
    doc = c.get("/api/documents/1").get_json()
    assert doc["status"] == "failed" and "queue unavailable" in doc["error"]
