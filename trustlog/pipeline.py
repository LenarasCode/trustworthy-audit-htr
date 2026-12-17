"""Critical workflow WF-1: scan -> lines -> text + confidence -> gating -> rules -> flags (with audit)."""
import io
import sys
import time

from PIL import Image

from . import audit
from .config import REPO_ROOT
from .calibration import Calibrator
from .db import Document, Flag, Line, Page
from .recognizer.base import LineResult
from .rules import RuleEngine, RuleLine
from .storage import LocalObjectStore
from .trust import gate_and_check

sys.path.insert(0, str(REPO_ROOT / "src"))


def segment(img: Image.Image, fragment_id: str | None) -> list[Image.Image]:
    """Line segmentation from prior work (src/line_pipeline.py). Falls back to the whole image as one
    line if the column rule cannot be found (e.g. an image that is not a journal fragment)."""
    from line_pipeline import segment_lines_wide
    try:
        return segment_lines_wide(img.convert("RGB"), fragment_id)
    except Exception:
        return [img.convert("RGB")]


def process_document(session, doc: Document, image_bytes: bytes, store: LocalObjectStore, recognizer,
                     engine: RuleEngine, tau: float, actor: str, fragment_id: str | None = None,
                     calibrator: Calibrator | None = None) -> dict:
    t0 = time.perf_counter()
    doc.status = "processing"
    calibrator = calibrator or Calibrator()
    img = Image.open(io.BytesIO(image_bytes))
    crops = segment(img, fragment_id)
    raw = recognizer.recognize(crops, {"fragment_id": fragment_id})
    if len(raw) != len(crops):
        raise RuntimeError("recognizer returned a different number of lines")
    results = [LineResult(r.text, calibrator(r.confidence)) for r in raw]

    page = Page(document=doc, page_no=1, model_version=recognizer.version, rules_version=engine.version)
    session.add(page)
    line_rows = {}
    for i, (crop, r) in enumerate(zip(crops, results, strict=True)):
        buf = io.BytesIO()
        crop.save(buf, format="PNG")
        row = Line(page=page, line_no=i, crop_key=store.put(buf.getvalue()), text=r.text,
                   confidence=round(float(r.confidence), 4), raw_confidence=round(float(raw[i].confidence), 4),
                   escalated=r.confidence < tau)
        session.add(row)
        line_rows[i] = row
    session.flush()

    gated, escalated = gate_and_check([RuleLine(i, r.text, r.confidence) for i, r in enumerate(results)],
                                      engine, tau)
    for g in gated:
        f = g.finding
        session.add(Flag(page=page, line_id=line_rows[f.line_no].id if f.line_no is not None else None,
                         rule_id=f.rule_id, rule_version=f.rule_version, severity=f.severity,
                         message=f.message, evidence=f.evidence, regulation_ref=f.regulation_ref,
                         gating=g.gating))
    doc.status = "done"
    summary = {"document_id": doc.id, "lines": len(crops), "escalated_lines": len(escalated),
               "flags": len(gated), "model_version": recognizer.version, "rules_version": engine.version,
               "tau": tau, "calibration": calibrator.source, "seconds": round(time.perf_counter() - t0, 3)}
    audit.append(session, actor, "document.processed", summary)
    return summary


class InlineJobRunner:
    """Runs the job in the request. trustlog.jobs.CeleryJobRunner has the same submit(doc_id, key, actor,
    fragment_id); both read the scan from the object store by its SHA-256 key."""

    def __init__(self, session_factory, store, recognizer, engine, tau, calibrator=None):
        self.sf, self.store, self.recognizer, self.engine, self.tau = session_factory, store, recognizer, engine, tau
        self.calibrator = calibrator or Calibrator()

    def submit(self, doc_id: int, key: str, actor: str, fragment_id: str | None = None) -> dict:
        image_bytes = self.store.get(key)
        with self.sf() as s, s.begin():
            doc = s.get(Document, doc_id)
            try:
                with s.begin_nested():  # savepoint: a failure leaves no half-written page
                    return process_document(s, doc, image_bytes, self.store, self.recognizer, self.engine,
                                            self.tau, actor, fragment_id, self.calibrator)
            except Exception as e:  # recorded, not swallowed: the clerk sees status=failed
                doc.status, doc.error = "failed", f"{type(e).__name__}: {e}"
                audit.append(s, actor, "document.failed", {"document_id": doc_id, "error": doc.error})
                return {"document_id": doc_id, "error": doc.error}
