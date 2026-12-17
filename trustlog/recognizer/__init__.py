"""Recognizer port (ADR-02). Adapters: stub (tests), oracle (demo without the model), trocr (real model)."""
from .base import LineResult, Recognizer


def make_recognizer(name: str, **kw) -> Recognizer:
    if name == "stub":
        from .stub import StubRecognizer
        return StubRecognizer(**kw)
    if name == "oracle":
        from .stub import OracleRecognizer
        return OracleRecognizer(**kw)
    if name == "trocr":
        from .trocr import TrOCRRecognizer
        return TrOCRRecognizer(**kw)
    raise ValueError(f"unknown recognizer '{name}' (expected stub | oracle | trocr)")


__all__ = ["LineResult", "Recognizer", "make_recognizer"]
