"""AT-21 (PB-14 calibration) and AT-22 (review queue order)."""
import io
import json

from trustlog.calibration import Calibrator, fit_platt
from trustlog.web import create_app, create_user


def test_AT21_platt_fit_lowers_overconfidence_and_keeps_order():
    conf = [0.7, 0.72, 0.75, 0.78, 0.8, 0.82, 0.85, 0.9] * 5
    y = [0, 0, 0, 0, 0, 1, 0, 1] * 5          # over-confident: ~25% correct at ~0.8 confidence
    a, b = fit_platt(conf, y)
    cal = Calibrator(a, b)
    out = [cal(c) for c in conf[:8]]
    assert out == sorted(out)                   # monotone: ranking kept
    assert sum(out) / 8 < 0.5                   # level brought down towards the 25% accuracy


def test_AT21_calibration_is_model_specific(tmp_path):
    f = tmp_path / "cal.json"
    f.write_text(json.dumps({"a": 3.0, "b": -6.0, "model": "trocr:x"}), encoding="utf-8")
    assert Calibrator.load(f, "trocr:x")(0.8) < 0.5
    assert Calibrator.load(f, "oracle-1")(0.8) == 0.8   # identity for another model
    assert Calibrator.load(tmp_path / "missing.json", "trocr:x")(0.8) == 0.8


def test_AT21_committed_calibration_meets_ece_target():
    from conftest import ROOT
    d = json.loads((ROOT / "results" / "calibration.json").read_text(encoding="utf-8"))
    assert d["calibrated_lofo_cv"]["ece"] <= 0.15 < d["raw"]["ece"]


def test_AT22_queue_lists_least_confident_first(cfg):
    from conftest import ROOT
    for name, role in [("clerk1", "clerk"), ("rev1", "reviewer")]:
        create_user(cfg, name, role, "pw-" + name)
    cfg.confidence_threshold = 0.5
    app = create_app(cfg)
    c = app.test_client()
    c.post("/login", data={"username": "clerk1", "password": "pw-clerk1"})
    data = (ROOT / "dataset" / "images" / "crop12.jpg").read_bytes()
    tok = c.get("/api/csrf").get_json()["csrf_token"]
    c.post("/api/documents", data={"file": (io.BytesIO(data), "crop12.jpg"), "fragment_id": "crop12"},
           headers={"X-CSRF-Token": tok}, content_type="multipart/form-data")
    r = app.test_client()
    r.post("/login", data={"username": "rev1", "password": "pw-rev1"})
    q = r.get("/api/queue").get_json()
    assert q and [x["confidence"] for x in q] == sorted(x["confidence"] for x in q)
    assert q[0]["rule_id"] == "TRUST-01"
    assert c.get("/api/queue").status_code == 403   # clerks do not see the review queue
