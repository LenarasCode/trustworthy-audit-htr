"""Fragment-grouped bootstrap of the mean line-CER difference TrOCR - Tesseract (same 105 lines), plus the
evidence coverage of rule findings (S6). Writes results/comparison_bootstrap.json.

    python poc/baseline_tesseract.py   # first, if results/baseline_tesseract.json is missing
    python poc/compare_bootstrap.py
"""
import csv
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from line_labels import LABELS  # noqa: E402

from trustlog.rules import RuleEngine, RuleLine  # noqa: E402


def main():
    tess = {(r["fragment"], r["line"]): r["cer"]
            for r in json.load(open(ROOT / "results/baseline_tesseract.json", encoding="utf-8"))["lines"]}
    tro = {(r["fragment"], int(r["line"])): float(r["cer"])
           for r in csv.DictReader(open(ROOT / "results/poc_lines.csv", encoding="utf-8"))}
    frags = sorted({k[0] for k in tro})
    by = {f: [(tro[k], tess[k]) for k in tro if k[0] == f] for f in frags}

    def diff(sample):
        pairs = [p for f in sample for p in by[f]]
        return statistics.mean(t for t, _ in pairs) - statistics.mean(q for _, q in pairs)

    rng = random.Random(20270101)  # noqa: S311 - resampling, not security
    boots = sorted(diff([rng.choice(frags) for _ in frags]) for _ in range(2000))
    eng = RuleEngine(ROOT / "trustlog/rules/rules.yaml")
    tot = ev = 0
    for fid in LABELS:
        for f in eng.run([RuleLine(i, t, 1.0) for i, t in sorted(LABELS[fid].items())]):
            tot += 1
            ev += bool(f.evidence) and bool(f.rule_version) and bool(f.regulation_ref)
    out = {"metric": "mean line CER difference TrOCR - Tesseract", "observed": diff(frags),
           "ci95": (boots[49], boots[1949]), "resamples": 2000, "grouped_by": "fragment", "seed": 20270101,
           "n_fragments": len(frags), "n_lines": len(tro),
           "evidence_coverage": {"findings": tot, "with_evidence_version_and_reference": ev}}
    json.dump(out, open(ROOT / "results/comparison_bootstrap.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
