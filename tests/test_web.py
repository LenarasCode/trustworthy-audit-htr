"""AT-01, AT-02, AT-03, AT-09, AT-11, AT-12: end-to-end workflow WF-1 through the web API, with the
model-free OracleRecognizer (the real TrOCR adapter is exercised by the PoC, not in CI)."""
import io

import pytest

from trustlog.web import PUBLIC_ENDPOINTS, create_app, create_user


@pytest.fixture
def app(cfg):
    for name, role in [("clerk1", "clerk"), ("rev1", "reviewer"), ("adm1", "admin")]:
        create_user(cfg, name, role, "pw-" + name)
    app = create_app(cfg)
    app.config["TESTING"] = True
    return app


def login(client, name):
    return client.post("/login", data={"username": name, "password": "pw-" + name})


def token(client):
    return client.get("/api/csrf").get_json()["csrf_token"]


def upload(client, data, name="crop21.jpg", fid="crop21"):
    return client.post("/api/documents", data={"file": (io.BytesIO(data), name), "fragment_id": fid},
                       headers={"X-CSRF-Token": token(client)}, content_type="multipart/form-data")


def test_AT11_every_route_is_public_or_role_protected(app):
    for rule in app.url_map.iter_rules():
        if rule.endpoint in PUBLIC_ENDPOINTS:
            continue
        view = app.view_functions[rule.endpoint]
        assert getattr(view, "_roles", None), f"route {rule.rule} has no @roles declaration"


def test_AT11_anonymous_api_call_is_refused(app):
    assert app.test_client().get("/api/documents/1").status_code == 401


def test_AT01_AT02_upload_segments_recognizes_and_stores_provenance(app, fragment_bytes):
    c = app.test_client()
    login(c, "clerk1")
    r = upload(c, fragment_bytes)
    assert r.status_code == 202, r.data
    s = r.get_json()
    assert s["lines"] >= 5 and "error" not in s
    doc = c.get(f"/api/documents/{s['document_id']}").get_json()
    page = doc["pages"][0]
    assert doc["status"] == "done" and len(doc["sha256"]) == 64
    assert page["model_version"].startswith("oracle") and page["rules_version"]
    assert all(0.0 <= ln["confidence"] <= 1.0 for ln in page["lines"])
    assert c.get(f"/lines/{page['lines'][0]['id']}/image").mimetype == "image/png"


def test_AT03_wrong_file_type_is_rejected(app):
    c = app.test_client()
    login(c, "clerk1")
    assert upload(c, b"not an image", name="notes.txt").status_code == 415


def test_AT04_e2e_low_confidence_lines_reach_human_queue(app):
    from conftest import ROOT
    c = app.test_client()
    login(c, "clerk1")
    data = (ROOT / "dataset" / "images" / "crop12.jpg").read_bytes()  # 11 of 16 lines have no reference
    s = upload(c, data, name="crop12.jpg", fid="crop12").get_json()
    page = c.get(f"/api/documents/{s['document_id']}").get_json()["pages"][0]
    low = {ln["id"] for ln in page["lines"] if ln["confidence"] < 0.5}
    queued = {f["line_id"] for f in page["flags"] if f["rule_id"] == "TRUST-01"}
    assert low and low == queued


def test_AT09_AT10_reviewer_decision_is_stored_and_audited(app, fragment_bytes):
    c = app.test_client()
    login(c, "clerk1")
    s = upload(c, fragment_bytes).get_json()
    flag = c.get(f"/api/documents/{s['document_id']}").get_json()["pages"][0]["flags"][0]
    # a clerk may not decide (FR-08 / BR-01)
    assert c.post(f"/flags/{flag['id']}/decision", json={"verdict": "accepted"},
                  headers={"X-CSRF-Token": token(c)}).status_code == 403
    c2 = app.test_client()
    login(c2, "rev1")
    r = c2.post(f"/flags/{flag['id']}/decision", json={"verdict": "rejected", "comment": "OCR error"},
                headers={"X-CSRF-Token": token(c2)})
    assert r.status_code == 200 and r.get_json()["status"] == "rejected"
    c3 = app.test_client()
    login(c3, "adm1")
    assert c3.get("/api/audit/verify").get_json() == {"intact": True, "first_broken_id": None}


def test_AT12_account_locks_after_five_failed_logins(app):
    c = app.test_client()
    for _ in range(5):
        assert c.post("/login", data={"username": "rev1", "password": "wrong"}).status_code == 401
    assert c.post("/login", data={"username": "rev1", "password": "pw-rev1"}).status_code == 423
