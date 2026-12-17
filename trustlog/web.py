"""Web Review Panel + Core API (thin slice, Flask).

Access control is deny-by-default (NFR-04, AD-05): every route must be wrapped in @roles(...) or listed
in PUBLIC_ENDPOINTS; tests/test_web.py fails if a route has neither.
"""
import functools
import hmac
import io
import logging
import secrets
from pathlib import Path

from PIL import Image
from flask import (Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for,
                   Response)
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from . import audit
from .calibration import Calibrator
from .config import Config
from .db import Decision, Document, Flag, Line, User, make_session_factory
from .pipeline import InlineJobRunner
from .recognizer import make_recognizer
from .rules import RuleEngine
from .storage import LocalObjectStore

PUBLIC_ENDPOINTS = {"static", "health", "login", "api_csrf"}
try:  # broker connection errors (Celery runner); OSError covers refused connections
    from kombu.exceptions import OperationalError as _KombuOperationalError
    QUEUE_ERRORS: tuple = (_KombuOperationalError, OSError)
except ImportError:  # pragma: no cover
    QUEUE_ERRORS = (OSError,)
MAX_FAILED_LOGINS = 5
VERDICTS = {"accepted", "rejected", "corrected"}


def roles(*allowed):
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            if "user" not in session:
                if request.path.startswith("/api/"):
                    abort(401)
                return redirect(url_for("login", next=request.path))
            if session["role"] not in allowed:
                abort(403)
            return fn(*a, **kw)
        wrapper._roles = allowed
        return wrapper
    return deco


CSRF_EXEMPT = {"login"}  # login has no session to abuse yet; every other state-changing endpoint needs the token
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                               "frame-ancestors 'none'; form-action 'self'",
}


def _csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def create_app(cfg: Config | None = None, recognizer=None) -> Flask:
    cfg = cfg or Config()
    app = Flask(__name__, template_folder=str(Path(__file__).parent / "templates"))
    key = cfg.secret_key
    if not key:  # S-02
        key = secrets.token_hex(32)
        logging.getLogger("trustlog").warning(
            "TRUSTLOG_SECRET_KEY not set: using a random key; sessions end on restart")
    app.config.update(SECRET_KEY=key, MAX_CONTENT_LENGTH=cfg.max_upload_mb * 1024 * 1024,
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=cfg.cookie_secure)
    app.jinja_env.globals["csrf_token"] = _csrf_token

    @app.before_request
    def _check_csrf():  # S-01
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.endpoint not in CSRF_EXEMPT:
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or ""
            expected = session.get("csrf", "")
            if not expected or not hmac.compare_digest(sent, expected):
                abort(403, "missing or invalid CSRF token")

    @app.after_request
    def _security_headers(resp):  # S-03
        for k, v in SECURITY_HEADERS.items():
            resp.headers.setdefault(k, v)
        return resp
    sf = make_session_factory(cfg.database_url)
    store = LocalObjectStore(cfg.storage_dir)
    engine = RuleEngine(cfg.rules_file)
    rec = recognizer or make_recognizer(cfg.recognizer, cfg)
    calibrator = Calibrator.load(cfg.calibration_file, rec.version)
    if cfg.job_runner == "celery":
        from .jobs import CeleryJobRunner
        runner = CeleryJobRunner(cfg)
    else:
        runner = InlineJobRunner(sf, store, rec, engine, cfg.confidence_threshold, calibrator)
    app.extensions["trustlog"] = {"sf": sf, "store": store, "runner": runner, "cfg": cfg}

    @app.get("/api/csrf")
    def api_csrf():
        return {"csrf_token": _csrf_token()}

    @app.get("/health")
    def health():
        return {"status": "ok", "recognizer": rec.version, "rules": engine.version,
                "tau": cfg.confidence_threshold, "calibration": calibrator.source}

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            with sf() as s, s.begin():
                u = s.execute(select(User).where(User.username == request.form.get("username", ""))
                              ).scalar_one_or_none()
                if u and u.failed_logins >= MAX_FAILED_LOGINS:
                    flash("Account locked after too many failed attempts. Ask an administrator.")
                    return render_template("login.html"), 423
                if u and check_password_hash(u.password_hash, request.form.get("password", "")):
                    u.failed_logins = 0
                    session.clear()
                    session.update(user=u.username, role=u.role)
                    audit.append(s, u.username, "auth.login", {})
                    return redirect(request.args.get("next") or url_for("documents"))
                if u:
                    u.failed_logins += 1
            flash("Wrong user name or password.")
            return render_template("login.html"), 401
        return render_template("login.html")

    @app.post("/logout")
    @roles("clerk", "reviewer", "admin")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @roles("clerk", "reviewer", "admin")
    def index():
        return redirect(url_for("documents"))

    @app.get("/documents")
    @roles("clerk", "reviewer", "admin")
    def documents():
        with sf() as s:
            docs = s.execute(select(Document).order_by(Document.id.desc())).scalars().all()
            open_counts = {d.id: sum(1 for p in d.pages for f in p.flags if f.status == "open") for d in docs}
            return render_template("documents.html", docs=docs, open_counts=open_counts)

    def _check_image(data: bytes) -> None:
        if not data:
            abort(400, "the file is empty")
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
        except Image.DecompressionBombError:
            abort(413, "image too large")
        except Exception:  # noqa: BLE001 - any decoder error means "not an image"
            abort(400, "the file is not a readable image")

    def _upload():
        f = request.files.get("file")
        if not f or not f.filename:
            abort(400, "file is required")
        if Path(f.filename).suffix.lower() not in cfg.allowed_extensions:
            abort(415, f"allowed types: {', '.join(cfg.allowed_extensions)}")
        data = f.read()
        _check_image(data)  # D-06: reject empty or undecodable files before anything is stored or queued
        with sf() as s, s.begin():
            doc = Document(filename=Path(f.filename).name, sha256=store.put(data), uploaded_by=session["user"])
            s.add(doc)
            s.flush()
            audit.append(s, session["user"], "document.uploaded", {"document_id": doc.id, "sha256": doc.sha256})
            doc_id, doc_key = doc.id, doc.sha256
        fid = request.form.get("fragment_id") or Path(f.filename).stem
        try:
            return runner.submit(doc_id, doc_key, session["user"], fid)
        except QUEUE_ERRORS as e:
            # F-1 (review of PR #57): broker down -> record the failure instead of leaving the document queued
            with sf() as s, s.begin():
                doc = s.get(Document, doc_id)
                doc.status, doc.error = "failed", f"job queue unavailable: {type(e).__name__}"
                audit.append(s, session["user"], "document.failed", {"document_id": doc_id, "error": doc.error})
            abort(503, "job queue unavailable; the document is marked failed and can be uploaded again")

    @app.post("/documents")
    @roles("clerk", "admin")
    def upload():
        summary = _upload()
        return redirect(url_for("document", doc_id=summary["document_id"]))

    @app.post("/api/documents")
    @roles("clerk", "admin")
    def api_upload():
        return jsonify(_upload()), 202

    def _doc_json(s, doc):
        return {"id": doc.id, "filename": doc.filename, "sha256": doc.sha256, "status": doc.status,
                "error": doc.error,
                "pages": [{"page_no": p.page_no, "model_version": p.model_version, "rules_version": p.rules_version,
                           "lines": [{"id": ln.id, "line_no": ln.line_no, "text": ln.text, "confidence": ln.confidence,
                                      "escalated": ln.escalated} for ln in p.lines],
                           "flags": [{"id": f.id, "rule_id": f.rule_id, "rule_version": f.rule_version,
                                      "severity": f.severity, "message": f.message, "evidence": f.evidence,
                                      "regulation_ref": f.regulation_ref, "gating": f.gating, "status": f.status,
                                      "line_id": f.line_id} for f in p.flags]} for p in doc.pages]}

    @app.get("/api/documents/<int:doc_id>")
    @roles("clerk", "reviewer", "admin")
    def api_document(doc_id):
        with sf() as s:
            doc = s.get(Document, doc_id) or abort(404)
            return jsonify(_doc_json(s, doc))

    @app.get("/documents/<int:doc_id>")
    @roles("clerk", "reviewer", "admin")
    def document(doc_id):
        with sf() as s:
            doc = s.get(Document, doc_id) or abort(404)
            data = _doc_json(s, doc)
            lines = {ln["id"]: ln for p in data["pages"] for ln in p["lines"]}
            return render_template("document.html", doc=data, lines=lines, can_decide=session["role"] == "reviewer")

    @app.get("/lines/<int:line_id>/image")
    @roles("clerk", "reviewer", "admin")
    def line_image(line_id):
        with sf() as s:
            line = s.get(Line, line_id) or abort(404)
            return Response(store.get(line.crop_key), mimetype="image/png")

    @app.post("/flags/<int:flag_id>/decision")
    @roles("reviewer")
    def decide(flag_id):
        verdict = request.form.get("verdict") or (request.get_json(silent=True) or {}).get("verdict")
        comment = request.form.get("comment") or (request.get_json(silent=True) or {}).get("comment", "")
        if verdict not in VERDICTS:
            abort(400, f"verdict must be one of {sorted(VERDICTS)}")
        with sf() as s, s.begin():
            flag = s.get(Flag, flag_id) or abort(404)
            s.add(Decision(flag=flag, reviewer=session["user"], verdict=verdict, comment=comment or ""))
            flag.status = verdict
            audit.append(s, session["user"], "flag.decided",
                         {"flag_id": flag_id, "rule_id": flag.rule_id, "verdict": verdict, "comment": comment or ""})
            doc_id = flag.page.document_id
        if request.is_json:
            return jsonify({"flag_id": flag_id, "status": verdict})
        return redirect(url_for("document", doc_id=doc_id))

    def _queue(s):
        """Open flags, least trustworthy text first (PB-14): line confidence ascending; page-level flags
        use the lowest confidence on their page; ties by severity (high first)."""
        sev = {"high": 0, "medium": 1, "low": 2}
        rows = s.execute(select(Flag).where(Flag.status == "open")).scalars().all()
        line_conf = {ln.id: ln.confidence for ln in s.execute(select(Line)).scalars()}
        out = []
        for f in rows:
            conf = line_conf.get(f.line_id) if f.line_id else min((ln.confidence for ln in f.page.lines), default=0.0)
            out.append({"flag_id": f.id, "document_id": f.page.document_id, "rule_id": f.rule_id,
                        "severity": f.severity, "gating": f.gating, "confidence": conf, "message": f.message,
                        "evidence": f.evidence, "line_id": f.line_id})
        out.sort(key=lambda q: (q["confidence"], sev.get(q["severity"], 3), q["flag_id"]))
        return out

    @app.get("/api/queue")
    @roles("reviewer", "admin")
    def api_queue():
        with sf() as s:
            return jsonify(_queue(s))

    @app.get("/queue")
    @roles("reviewer", "admin")
    def queue():
        with sf() as s:
            return render_template("queue.html", items=_queue(s))

    @app.get("/api/audit/verify")
    @roles("admin")
    def audit_verify():
        with sf() as s:
            ok, broken = audit.verify_chain(s)
            return jsonify({"intact": ok, "first_broken_id": broken})

    return app


def create_user(cfg: Config, username: str, role: str, password: str):
    if role not in {"clerk", "reviewer", "admin"}:
        raise ValueError("role must be clerk, reviewer or admin")
    sf = make_session_factory(cfg.database_url)
    with sf() as s, s.begin():
        s.add(User(username=username, role=role, password_hash=generate_password_hash(password)))
        audit.append(s, "cli", "user.created", {"username": username, "role": role})
