"""Model-free recognizers.

StubRecognizer: fixed outputs for unit tests.
OracleRecognizer: returns the reference transcription of a known dataset fragment (src/line_labels.py)
with confidence 0.99, and an empty, low-confidence result (0.05) for lines that have no reference.
It exists so that the whole workflow can be demonstrated and tested without downloading the 1.4 GB model;
it is never used to report recognition quality.
"""
import sys

from PIL import Image

from ..config import REPO_ROOT
from .base import LineResult


class StubRecognizer:
    version = "stub-1"

    def __init__(self, outputs: list[tuple[str, float]] | None = None):
        self.outputs = outputs or []

    def recognize(self, lines: list[Image.Image], context: dict | None = None) -> list[LineResult]:
        res = []
        for i, _ in enumerate(lines):
            text, conf = self.outputs[i] if i < len(self.outputs) else ("", 0.0)
            res.append(LineResult(text, conf))
        return res


class OracleRecognizer:
    version = "oracle-line_labels-1"

    def __init__(self):
        sys.path.insert(0, str(REPO_ROOT / "src"))
        from line_labels import LABELS  # prior work: reference line labels
        self.labels = LABELS

    def recognize(self, lines: list[Image.Image], context: dict | None = None) -> list[LineResult]:
        fid = (context or {}).get("fragment_id")
        known = self.labels.get(fid, {})
        return [LineResult(known[i], 0.99) if i in known else LineResult("", 0.05) for i in range(len(lines))]


class ReplayRecognizer:
    """Replays recorded TrOCR output (results/poc_lines.csv: text and raw confidence per fragment line).

    For the user pilot on a laptop without the 1.4 GB model: participants see the real model output of
    PoC-1, not the reference text. Lines without a recording get an empty, low-confidence result.
    The version is "replay:" + the recorded model, so provenance shows that the text was replayed and the
    calibration fitted for that model still applies.
    """

    version = "replay:trocr:kazars24/trocr-base-handwritten-ru"

    def __init__(self, path=None):
        import csv
        path = path or REPO_ROOT / "results" / "poc_lines.csv"
        self.rows = {}
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                self.rows[(r["fragment"], int(r["line"]))] = (r["hyp"], float(r["confidence"]))

    def recognize(self, lines: list[Image.Image], context: dict | None = None) -> list[LineResult]:
        fid = (context or {}).get("fragment_id")
        return [LineResult(*self.rows[(fid, i)]) if (fid, i) in self.rows else LineResult("", 0.05)
                for i in range(len(lines))]
