"""PB-14: fit Platt calibration on the development lines of PoC-1 and check it by cross-validation.

Input: results/poc_lines.csv (PoC-1 output, committed). No new recognition run is needed.
Output: results/calibration.json (parameters fitted on all development lines + CV metrics).
Leakage control: folds are by fragment; each fragment's lines are scored by parameters fitted without it.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "poc")]
from metrics import auroc, ece  # noqa: E402

from trustlog.calibration import Calibrator, fit_platt  # noqa: E402

USABLE_CER = 0.30


def main():
    rows = list(csv.DictReader(open(ROOT / "results" / "poc_lines.csv", encoding="utf-8")))
    conf = [float(r["confidence"]) for r in rows]
    y = [int(float(r["cer"]) <= USABLE_CER) for r in rows]
    frags = sorted({r["fragment"] for r in rows})
    cv_cal = [None] * len(rows)
    skipped = 0
    for f in frags:  # leave-one-fragment-out
        tr = [i for i, r in enumerate(rows) if r["fragment"] != f]
        te = [i for i, r in enumerate(rows) if r["fragment"] == f]
        a, b = fit_platt([conf[i] for i in tr], [y[i] for i in tr])
        cal = Calibrator(a, b)
        for i in te:
            cv_cal[i] = cal(conf[i])
    a, b = fit_platt(conf, y)
    out = {
        "a": a, "b": b, "model": "trocr:kazars24/trocr-base-handwritten-ru", "source": "results/poc_lines.csv (105 development lines, PoC-1)", "usable_cer": USABLE_CER,
        "n_lines": len(rows), "n_fragments": len(frags), "usable_share": sum(y) / len(y),
        "raw": {"mean_conf": sum(conf) / len(conf), "ece": ece(conf, y), "auroc": auroc(conf, y)},
        "calibrated_lofo_cv": {"mean_conf": sum(cv_cal) / len(cv_cal), "ece": ece(cv_cal, y), "auroc": auroc(cv_cal, y)},
        "skipped_folds": skipped,
    }
    (ROOT / "results" / "calibration.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
