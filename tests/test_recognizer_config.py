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
