"""AT-23 (PB-21): TrOCR speed options reach the adapter from configuration, without loading the model."""
import trustlog.recognizer.trocr as trocr_mod
from trustlog.recognizer import make_recognizer


def test_AT23_trocr_options_from_config(cfg, monkeypatch):
    seen = {}

    class Fake:
        def __init__(self, **kw):
            seen.update(kw)
            self.version = "fake"

    monkeypatch.setattr(trocr_mod, "TrOCRRecognizer", lambda **kw: Fake(**kw))
    cfg.trocr_quantize, cfg.trocr_max_new_tokens = True, 40
    make_recognizer("trocr", cfg)
    assert seen == {"model_name": cfg.trocr_model, "revision": cfg.trocr_revision, "quantize": True,
                    "max_new_tokens": 40}
    make_recognizer("trocr", cfg, max_new_tokens=64)
    assert seen["max_new_tokens"] == 64


def test_AT23_unknown_recognizer_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        make_recognizer("magic")


def test_AT27_replay_recognizer_returns_recorded_trocr_output_and_uses_its_calibration():
    """Pilot set-up without the model: the reviewer sees the real PoC-1 TrOCR text, calibrated."""
    import csv

    from PIL import Image

    from trustlog.calibration import Calibrator
    from trustlog.config import REPO_ROOT
    from trustlog.recognizer import make_recognizer

    rec = make_recognizer("replay")
    rows = [r for r in csv.DictReader(open(REPO_ROOT / "results" / "poc_lines.csv", encoding="utf-8"))
            if r["fragment"] == "crop21"]
    out = rec.recognize([Image.new("L", (10, 10))] * 9, {"fragment_id": "crop21"})
    for r in rows:
        assert out[int(r["line"])].text == r["hyp"]
        assert out[int(r["line"])].confidence == float(r["confidence"])
    assert out[8].confidence == 0.05                      # no recording for this line
    cal = Calibrator.load(REPO_ROOT / "results" / "calibration.json", rec.version)
    assert cal.source.startswith("results/poc_lines.csv")  # the TrOCR calibration, not the identity
    assert rec.version.startswith("replay:")              # provenance says the text was replayed
