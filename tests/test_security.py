"""Security tests (Assignment 4), mapped to OWASP Top 10 (2021). IDs ST-xx are in docs/a4/security.md."""
import io

import pytest
from PIL import Image

from trustlog.web import create_app, create_user


@pytest.fixture
def app(cfg):
    for name, role in [("clerk1", "clerk"), ("rev1", "reviewer"), ("adm1", "admin")]:
        create_user(cfg, name, role, "pw-" + name)
    app = create_app(cfg)
    app.config["TESTING"] = True
    return app


def login(client, name):
    client.post("/login", data={"username": name, "password": "pw-" + name})
    return client


def csrf(client):
    """Token for state-changing requests (empty before the fix, so the old tests still run)."""
    r = client.get("/api/csrf")
    return r.get_json().get("csrf_token", "") if r.status_code == 200 else ""


def upload(client, data, name="crop12.jpg", fid="crop12"):
    return client.post("/api/documents", data={"file": (io.BytesIO(data), name), "fragment_id": fid},
                       headers={"X-CSRF-Token": csrf(client)}, content_type="multipart/form-data")


def test_ST01_A01_decision_without_csrf_token_is_refused(app):
    from conftest import ROOT
    c = login(app.test_client(), "clerk1")
    upload(c, (ROOT / "dataset" / "images" / "crop21.jpg").read_bytes(), "crop21.jpg", "crop21")
    r = login(app.test_client(), "rev1")
    flag = r.get("/api/documents/1").get_json()["pages"][0]["flags"][0]
    # a cross-site form post carries the session cookie but cannot know the token
    resp = r.post(f"/flags/{flag['id']}/decision", data={"verdict": "accepted"})
    assert resp.status_code == 403


def test_ST02_A01_upload_without_csrf_token_is_refused(app):
    c = login(app.test_client(), "clerk1")
    resp = c.post("/api/documents", data={"file": (io.BytesIO(b"x"), "a.jpg")}, content_type="multipart/form-data")
    assert resp.status_code == 403


def test_ST03_A02_A07_session_key_is_not_the_published_default(cfg):
    from flask.sessions import SecureCookieSessionInterface
    cfg.secret_key = None
    app = create_app(cfg)
    assert app.secret_key and app.secret_key != "dev-only-change-me"
    # a cookie forged with the published default key must not give admin access
    forger = create_app(cfg)
    forger.secret_key = "dev-only-change-me"
    s = SecureCookieSessionInterface().get_signing_serializer(forger)
    cookie = s.dumps({"user": "mallory", "role": "admin"})
    c = app.test_client()
    c.set_cookie("session", cookie)
    assert c.get("/api/audit/verify").status_code == 401


def test_ST04_A03_sql_injection_in_login_fails(app):
    c = app.test_client()
    r = c.post("/login", data={"username": "' OR '1'='1' --", "password": "' OR '1'='1"})
    assert r.status_code == 401 and c.get("/api/queue").status_code == 401


def test_ST05_A03_html_in_filename_and_comment_is_escaped(app):
    # first version used "<script>...</script>.jpg": the "/" made Path().name drop the payload (test defect T-1)
    from conftest import ROOT
    payload = "<img src=x onerror=alert(1)>"
    c = login(app.test_client(), "clerk1")
    data = (ROOT / "dataset" / "images" / "crop21.jpg").read_bytes()
    upload(c, data, name=payload + ".jpg", fid="crop21")
    html = c.get("/documents").get_data(as_text=True)
    assert payload not in html and "&lt;img src=x onerror=alert(1)&gt;" in html
    r = login(app.test_client(), "rev1")
    flag = r.get("/api/documents/1").get_json()["pages"][0]["flags"][0]
    r.post(f"/flags/{flag['id']}/decision", json={"verdict": "rejected", "comment": payload},
           headers={"X-CSRF-Token": csrf(r)})
    page = r.get("/documents/1").get_data(as_text=True)
    assert payload not in page


def test_ST06_A04_path_traversal_filename_is_not_used_as_path(app, cfg):
    from conftest import ROOT
    c = login(app.test_client(), "clerk1")
    data = (ROOT / "dataset" / "images" / "crop21.jpg").read_bytes()
    r = upload(c, data, name="../../../../tmp/evil.jpg", fid="crop21")
    assert r.status_code == 202
    doc = c.get(f"/api/documents/{r.get_json()['document_id']}").get_json()
    assert doc["filename"] == "evil.jpg"
    assert all(p.parent.parent == cfg.storage_dir for p in cfg.storage_dir.rglob("*") if p.is_file())


def test_ST07_A04_decompression_bomb_is_rejected_cleanly(app):
    buf = io.BytesIO()
    Image.new("1", (30000, 30000)).save(buf, format="PNG")   # tiny file, 900 megapixels when decoded
    c = login(app.test_client(), "clerk1")
    r = upload(c, buf.getvalue(), name="bomb.png", fid="bomb")
    assert r.status_code in (202, 400, 413)
    if r.status_code == 202:
        doc = c.get(f"/api/documents/{r.get_json()['document_id']}").get_json()
        assert doc["status"] == "failed"


def test_ST08_A05_security_headers_present(app):
    r = app.test_client().get("/login")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert "frame-ancestors 'none'" in r.headers.get("Content-Security-Policy", "")


def test_ST09_A05_no_traceback_in_error_responses(app):
    c = login(app.test_client(), "rev1")
    r = c.post("/flags/999/decision", json={"verdict": "accepted"}, headers={"X-CSRF-Token": csrf(c)})
    body = r.get_data(as_text=True)
    assert r.status_code == 404 and "Traceback" not in body


def test_ST10_A08_model_download_is_pinned_to_a_revision(cfg):
    assert cfg.trocr_revision and len(cfg.trocr_revision) == 40
