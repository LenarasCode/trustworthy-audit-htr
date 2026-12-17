"""BT-01..BT-10: boundary and failure cases (Assignment 4). Each test names the boundary it checks."""
import io
from pathlib import Path

import pytest

from trustlog import audit
from trustlog.db import make_session_factory
from trustlog.rules import RuleEngine, RuleLine
from trustlog.rules.core import AngleOutOfRange, PercentOutOfRange, UnreadablePage
from trustlog.trust import gate_and_check
from trustlog.web import create_app, create_user

RULES_FILE = Path(__file__).resolve().parent.parent / "trustlog" / "rules" / "rules.yaml"


@pytest.fixture
def app(cfg):
    for name, role in [("clerk1", "clerk"), ("rev1", "reviewer")]:
        create_user(cfg, name, role, "pw-" + name)
    a = create_app(cfg)
    a.config["TESTING"] = True
    return a


def _login(c, name):
    c.post("/login", data={"username": name, "password": "pw-" + name})
    return c.get("/api/csrf").get_json()["csrf_token"]


def _upload(c, tok, data, name):
    return c.post("/api/documents", data={"file": (io.BytesIO(data), name), "fragment_id": "crop21"},
                  headers={"X-CSRF-Token": tok}, content_type="multipart/form-data")


def test_BT01_confidence_exactly_tau_is_confident_and_just_below_is_escalated():
    lines = [RuleLine(0, "Андезибазальты серые", 0.50), RuleLine(1, "Порода серая", 0.4999)]
    _, escalated = gate_and_check(lines, RuleEngine(RULES_FILE), tau=0.5)
    assert escalated == [1]


def test_BT02_default_tau_1_escalates_every_line_even_at_0_99():
    lines = [RuleLine(i, "Андезибазальты серые", 0.99) for i in range(3)]
    _, escalated = gate_and_check(lines, RuleEngine(RULES_FILE), tau=1.0)
    assert escalated == [0, 1, 2]


def test_BT03_percent_boundary_100_passes_101_fails():
    r = PercentOutOfRange()
    assert r.check([RuleLine(0, "кварц 100%", 1.0)], {"max_percent": 100}) == []
    assert len(r.check([RuleLine(0, "кварц 101%", 1.0)], {"max_percent": 100})) == 1


def test_BT04_angle_boundary_90_passes_91_fails():
    r = AngleOutOfRange()
    assert r.check([RuleLine(0, "под углом 90°", 1.0)], {}) == []
    assert len(r.check([RuleLine(0, "под углом 91°", 1.0)], {})) == 1


def test_BT05_unreadable_page_boundary_min_lines():
    r = UnreadablePage()
    two = [RuleLine(0, "Андезибазальты", 1.0), RuleLine(1, "серые", 1.0)]
    assert r.check(two, {"min_lines": 2}) == []
    assert len(r.check(two[:1], {"min_lines": 2})) == 1
    assert len(r.check([], {"min_lines": 2})) == 1


def test_BT06_empty_upload_is_rejected_not_crashing(app):
    c = app.test_client()
    tok = _login(c, "clerk1")
    r = _upload(c, tok, b"", "empty.jpg")
    assert 400 <= r.status_code < 500


def test_BT07_upload_over_size_limit_gives_413(app, cfg):
    c = app.test_client()
    tok = _login(c, "clerk1")
    big = b"\xff\xd8" + b"0" * (cfg.max_upload_mb * 1024 * 1024 + 1)
    assert _upload(c, tok, big, "big.jpg").status_code == 413


def test_BT08_extension_check_is_case_insensitive(app, fragment_bytes):
    c = app.test_client()
    tok = _login(c, "clerk1")
    assert _upload(c, tok, fragment_bytes, "CROP21.JPG").status_code == 202
    assert _upload(c, tok, fragment_bytes, "crop21.jpg.exe").status_code == 415


def test_BT09_lockout_boundary_four_failures_still_allow_login(app):
    c = app.test_client()
    for _ in range(4):
        assert c.post("/login", data={"username": "rev1", "password": "wrong"}).status_code == 401
    assert c.post("/login", data={"username": "rev1", "password": "pw-rev1"}).status_code in (200, 302)


def test_BT10_empty_audit_log_verifies_and_single_record_chain_is_valid(db_url):
    S = make_session_factory(db_url)
    with S() as s:
        assert audit.verify_chain(s) == (True, None)
        audit.append(s, "t", "boundary", {"k": 1})
        s.commit()
        assert audit.verify_chain(s) == (True, None)
