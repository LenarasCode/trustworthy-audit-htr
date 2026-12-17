"""Score the pilot: per-condition median time, success rate, text CER against the reference and SUS.

    python docs/a4/pilot/score_pilot.py docs/a4/pilot/pilot_results.csv
"""
import csv
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "poc")]
from line_labels import LABELS  # noqa: E402
from metrics import cer  # noqa: E402


def sus(row):
    s = [int(row[f"sus{i}"]) for i in range(1, 11) if row.get(f"sus{i}")]
    if len(s) != 10:
        return None
    return 2.5 * sum((v - 1) if i % 2 == 0 else (5 - v) for i, v in enumerate(s))


def main(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for cond in sorted({r["condition"] for r in rows}):
        rs = [r for r in rows if r["condition"] == cond]
        cers = []
        for r in rs:
            ref = " ".join(t for _, t in sorted(LABELS.get(r["fragment"], {}).items()))
            if ref and r["final_text"]:
                cers.append(cer(ref, r["final_text"]))
        agree = [int(r["flags_agree_with_reference"]) / int(r["flags_decided"])
                 for r in rs if r["flags_decided"] not in ("", "0")]
        print(f"condition {cond}: n={len(rs)}, median time {statistics.median(float(r['time_s']) for r in rs):.0f} s, "
              f"success {statistics.mean(float(r['success']) for r in rs):.2f}, "
              f"median text CER {statistics.median(cers) if cers else float('nan'):.3f}, "
              f"flag agreement {statistics.mean(agree) if agree else float('nan'):.2f}")
    scores = [s for s in (sus(r) for r in rows) if s is not None]
    if scores:
        print(f"SUS: mean {statistics.mean(scores):.1f} over {len(scores)} questionnaires")


if __name__ == "__main__":
    main(sys.argv[1])
