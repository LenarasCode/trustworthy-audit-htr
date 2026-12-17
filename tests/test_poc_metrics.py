"""Unit tests for the PoC metric code, so that the PoC numbers rest on checked arithmetic."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "poc"))
from metrics import auroc, cer, choose_tau, ece, percentile, precision_coverage  # noqa: E402


def test_cer_basic():
    assert cer("порода", "порода") == 0
    assert cer("абв", "абг") == 1 / 3
    assert cer("ab", "") == 1.0
    assert cer("  a  b ", "a b") == 0


def test_auroc_perfect_random_and_ties():
    assert auroc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]) == 1.0
    assert auroc([0.1, 0.2, 0.8, 0.9], [1, 1, 0, 0]) == 0.0
    assert auroc([0.5, 0.5], [1, 0]) == 0.5
    assert math.isnan(auroc([0.1, 0.2], [1, 1]))


def test_ece_perfectly_calibrated_is_zero():
    conf = [0.05] * 20 + [0.95] * 20
    correct = [0] * 19 + [1] + [1] * 19 + [0]
    assert abs(ece(conf, correct)) < 1e-9


def test_choose_tau_and_precision():
    conf = [0.1, 0.2, 0.6, 0.7, 0.8, 0.9]
    ok = [0, 0, 0, 1, 1, 1]
    t = choose_tau(conf, ok, 0.8)
    assert t == 0.7
    assert precision_coverage(conf, ok, t) == (1.0, 0.5)
    assert choose_tau([0.1, 0.2], [0, 0], 0.8) is None


def test_percentile():
    assert percentile([1, 2, 3, 4], 0.5) == 2.5
