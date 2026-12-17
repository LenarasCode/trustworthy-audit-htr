"""Append-only audit log with a SHA-256 hash chain (FR-09, NFR-05, AD-06 of Assignment 1).

Each record stores hash(prev_hash + canonical JSON of its own content). Editing or deleting any past
row breaks the chain, which verify_chain() reports with the first broken record id.
"""
import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select

from .db import AuditLog

GENESIS = "0" * 64


def _digest(prev_hash: str, ts: str, actor: str, action: str, payload: dict) -> str:
    body = json.dumps({"ts": ts, "actor": actor, "action": action, "payload": payload},
                      sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256((prev_hash + body).encode("utf-8")).hexdigest()


def append(session, actor: str, action: str, payload: dict) -> AuditLog:
    """Add one record in the caller's transaction, so the business change and its audit row
    commit together or not at all."""
    last = session.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(1)).scalar_one_or_none()
    prev = last.hash if last else GENESIS
    ts = datetime.now(timezone.utc).isoformat()
    rec = AuditLog(ts=ts, actor=actor, action=action, payload=payload, prev_hash=prev,
                   hash=_digest(prev, ts, actor, action, payload))
    session.add(rec)
    session.flush()
    return rec


def verify_chain(session) -> tuple[bool, int | None]:
    """Return (True, None) if intact, else (False, id of the first broken record)."""
    prev = GENESIS
    for rec in session.execute(select(AuditLog).order_by(AuditLog.id)).scalars():
        if rec.prev_hash != prev or rec.hash != _digest(prev, rec.ts, rec.actor, rec.action, rec.payload):
            return False, rec.id
        prev = rec.hash
    return True, None
