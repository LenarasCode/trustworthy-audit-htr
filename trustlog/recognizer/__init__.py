"""Recognizer port (ADR-02). Adapters: stub (tests), oracle (demo without the model),
replay (recorded TrOCR output, for the pilot), trocr (real model)."""
from .base import LineResult, Recognizer


def make_recognizer(name: str, cfg=None, **kw) -> Recognizer:
    """cfg (trustlog.config.Config) supplies TrOCR options; keyword arguments override it."""
    if name == "trocr" and cfg is not None:
        kw = {"model_name": cfg.trocr_model, "revision": cfg.trocr_revision, "quantize": cfg.trocr_quantize,
              "max_new_tokens": cfg.trocr_max_new_tokens, **kw}
    if name == "stub":
        from .stub import StubRecognizer
        return StubRecognizer(**kw)
    if name == "oracle":
        from .stub import OracleRecognizer
        return OracleRecognizer(**kw)
    if name == "replay":
        from .stub import ReplayRecognizer
        return ReplayRecognizer(**kw)
    if name == "trocr":
        from .trocr import TrOCRRecognizer
        return TrOCRRecognizer(**kw)
    raise ValueError(f"unknown recognizer '{name}' (expected stub | oracle | replay | trocr)")


__all__ = ["LineResult", "Recognizer", "make_recognizer"]
