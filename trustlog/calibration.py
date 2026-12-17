"""Platt scaling of recognizer confidence (PB-14, NFR-07).

PoC-1 showed raw TrOCR confidence is over-confident (mean 0.73 vs 9.5% usable lines, ECE 0.63) but still
ranks lines (AUROC 0.79). Platt scaling maps c -> sigmoid(a * logit(c) + b), which keeps the ranking and
fixes the level. Parameters are fitted on development lines only (evaluation protocol) and stored as JSON.
"""
import json
import math
from dataclasses import dataclass
from pathlib import Path

EPS = 1e-6


def _logit(c: float) -> float:
    c = min(max(c, EPS), 1 - EPS)
    return math.log(c / (1 - c))


@dataclass
class Calibrator:
    a: float = 1.0
    b: float = 0.0
    source: str = "identity"

    def __call__(self, c: float) -> float:
        z = self.a * _logit(c) + self.b
        return 1.0 / (1.0 + math.exp(-z))

    @classmethod
    def load(cls, path: str | Path | None, model_version: str | None = None) -> "Calibrator":
        """Parameters are model-specific: a file fitted for another model gives the identity mapping."""
        if not path or not Path(path).exists():
            return cls()
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if model_version is not None:
            model_version = model_version.removeprefix("replay:")  # recorded output of the same model
        if model_version is not None and d.get("model") and d["model"] != model_version:
            return cls(source=f"identity (calibration is for {d['model']})")
        return cls(float(d["a"]), float(d["b"]), d.get("source", str(path)))


def fit_platt(conf: list[float], y: list[int], l2: float = 1e-3, iters: int = 100) -> tuple[float, float]:
    """Logistic regression of y on logit(conf) by Newton's method with a small L2 penalty on a and b.
    Returns (a, b). Requires at least one positive and one negative."""
    if not (0 < sum(y) < len(y)):
        raise ValueError("need both classes to fit calibration")
    x = [_logit(c) for c in conf]
    a, b = 1.0, 0.0
    for _ in range(iters):
        ga = gb = haa = hab = hbb = 0.0
        for xi, yi in zip(x, y, strict=True):
            p = 1.0 / (1.0 + math.exp(-(a * xi + b)))
            w = p * (1 - p)
            ga += (p - yi) * xi
            gb += p - yi
            haa += w * xi * xi
            hab += w * xi
            hbb += w
        ga += l2 * a
        gb += l2 * b
        haa += l2
        hbb += l2
        det = haa * hbb - hab * hab
        if abs(det) < 1e-12:
            break
        da = (hbb * ga - hab * gb) / det
        db = (haa * gb - hab * ga) / det
        a, b = a - da, b - db
        if abs(da) + abs(db) < 1e-9:
            break
    return a, b
