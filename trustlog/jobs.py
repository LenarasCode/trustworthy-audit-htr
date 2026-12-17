"""Celery job runner (PB-12, AD-01/AD-07 of Assignment 1).

The web process stores the scan, writes the document row and enqueues {doc_id, object key, actor, fragment};
a worker loads the scan from the object store and runs the same process_document() as the inline runner.
Only the 64-character key crosses the broker, never the image bytes.

Reliability settings: acks_late (a task is acknowledged only after it finishes, so a crashed worker's task is
redelivered), prefetch 1, up to 3 retries with exponential backoff for transient errors.
"""
from functools import lru_cache

from celery import Celery

from . import audit
from .calibration import Calibrator
from .config import Config
from .db import Document, make_session_factory
from .pipeline import process_document
from .recognizer import make_recognizer
from .rules import RuleEngine
from .storage import LocalObjectStore

celery_app = Celery("trustlog")


def configure(cfg: Config) -> Celery:
    eager = cfg.broker_url == "eager"
    celery_app.conf.update(broker_url=None if eager else cfg.broker_url, result_backend=None, task_acks_late=True,
                           task_reject_on_worker_lost=True, worker_prefetch_multiplier=1,
                           task_serializer="json", accept_content=["json"], task_always_eager=eager)
    # Defect D-05 (found by test_celery_runner.py): the module-level app caches its broker connection pool from the
    # first configuration; a later configure() with another broker kept using the old one ("Name or service not
    # known"). Drop the cached pools so the new broker_url takes effect.
    celery_app.close()
    celery_app._pool = None
    celery_app.amqp._producer_pool = None
    return celery_app


@lru_cache(maxsize=1)
def _worker_context():
    """Built once per worker process: the model is loaded once, not per task (AD-02 of Assignment 1)."""
    cfg = Config()
    rec = make_recognizer(cfg.recognizer, cfg)
    return (cfg, make_session_factory(cfg.database_url), LocalObjectStore(cfg.storage_dir), rec,
            RuleEngine(cfg.rules_file), Calibrator.load(cfg.calibration_file, rec.version))


class TransientError(Exception):
    """Errors worth retrying (database or storage briefly unavailable)."""


@celery_app.task(bind=True, name="trustlog.process_document", autoretry_for=(TransientError,),
                 retry_backoff=True, retry_kwargs={"max_retries": 3})
def process_document_task(self, doc_id: int, key: str, actor: str, fragment_id: str | None = None) -> dict:
    cfg, sf, store, rec, engine, cal = _worker_context()
    try:
        data = store.get(key)
    except OSError as e:
        raise TransientError(str(e)) from e
    with sf() as s, s.begin():
        doc = s.get(Document, doc_id)
        if doc is None:
            return {"document_id": doc_id, "error": "document not found"}
        if doc.status == "done":  # redelivered after a crash that happened after commit: do not process twice
            return {"document_id": doc_id, "status": "done", "duplicate": True}
        try:
            with s.begin_nested():
                return process_document(s, doc, data, store, rec, engine, cfg.confidence_threshold, actor,
                                        fragment_id, cal)
        except Exception as e:
            doc.status, doc.error = "failed", f"{type(e).__name__}: {e}"
            audit.append(s, actor, "document.failed", {"document_id": doc_id, "error": doc.error})
            return {"document_id": doc_id, "error": doc.error}


class CeleryJobRunner:
    """Same submit() as InlineJobRunner, but returns at once with status 'queued' (NFR-01: ack <= 1 s)."""

    def __init__(self, cfg: Config):
        configure(cfg)

    def submit(self, doc_id: int, key: str, actor: str, fragment_id: str | None = None) -> dict:
        res = process_document_task.delay(doc_id, key, actor, fragment_id)
        return {"document_id": doc_id, "status": "queued", "task_id": res.id}
