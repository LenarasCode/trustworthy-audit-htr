"""Metric functions for the PoC (unit-tested in tests/test_poc_metrics.py)."""
import math
import random
import re


def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(ref: str, hyp: str) -> float:
    ref, hyp = normalize(ref), normalize(hyp)
    return levenshtein(ref, hyp) / max(1, len(ref))


def auroc(scores: list[float], labels: list[int]) -> float:
    """Probability that a random positive scores higher than a random negative (ties count 1/2)."""
    pos = [s for s, y in zip(scores, labels, strict=True) if y]
    neg = [s for s, y in zip(scores, labels, strict=True) if not y]
    if not pos or not neg:
        return float("nan")
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def ece(conf: list[float], correct: list[int], bins: int = 10) -> float:
    """Expected calibration error with equal-width bins."""
    n = len(conf)
    total = 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, c in enumerate(conf) if (lo <= c < hi) or (b == bins - 1 and c == 1.0)]
        if idx:
            acc = sum(correct[i] for i in idx) / len(idx)
            avg = sum(conf[i] for i in idx) / len(idx)
            total += len(idx) / n * abs(acc - avg)
    return total


def choose_tau(conf: list[float], correct: list[int], target_precision: float) -> float | None:
    """Lowest threshold whose accepted set (conf >= tau) has precision >= target. None if none does."""
    for t in sorted(set(conf)):
        acc = [c for s, c in zip(conf, correct, strict=True) if s >= t]
        if acc and sum(acc) / len(acc) >= target_precision:
            return t
    return None


def precision_coverage(conf, correct, tau):
    acc = [c for s, c in zip(conf, correct, strict=True) if s >= tau]
    prec = sum(acc) / len(acc) if acc else float("nan")
    return prec, len(acc) / len(conf)


def bootstrap_ci(fn, n_items: int, reps: int = 2000, seed: int = 7, alpha: float = 0.05):
    rng = random.Random(seed)  # noqa: S311  bootstrap resampling, not cryptography
    vals = []
    for _ in range(reps):
        idx = [rng.randrange(n_items) for _ in range(n_items)]
        v = fn(idx)
        if not math.isnan(v):
            vals.append(v)
    vals.sort()
    if not vals:
        return float("nan"), float("nan")
    return vals[int(alpha / 2 * len(vals))], vals[int((1 - alpha / 2) * len(vals)) - 1]


def percentile(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return xs[f] if f == c else xs[f] + (xs[c] - xs[f]) * (k - f)
