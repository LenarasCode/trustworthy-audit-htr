"""Baseline for PB-21 / evaluation: Tesseract 5 (rus, --psm 7) on the same 105 PoC-1 line crops.

Same segmentation (src/line_pipeline.segment_lines_wide), same references (src/line_labels) and
same CER definition (poc/metrics.cer) as poc_confidence.py, so the numbers compare with TrOCR.
Writes results/baseline_tesseract.json. Needs the `tesseract` binary with the `rus` language pack.

    python poc/baseline_tesseract.py
"""
import csv
import json
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "src", ROOT / "poc"):
    sys.path.insert(0, str(p))

from line_labels import LABELS  # noqa: E402
from line_pipeline import segment_lines_wide  # noqa: E402
from metrics import cer, percentile  # noqa: E402
from PIL import Image  # noqa: E402


def main():
    ver = subprocess.run(["tesseract", "--version"],  # noqa: S603,S607
                         capture_output=True, text=True).stdout.splitlines()[0]
    rows, tmp = [], Path(tempfile.mkdtemp())
    for fid in sorted(LABELS):
        crops = segment_lines_wide(Image.open(ROOT / "dataset" / "images" / f"{fid}.jpg").convert("RGB"), fid)
        for idx, ref in sorted(LABELS[fid].items()):
            if idx >= len(crops):
                continue
            f = tmp / "l.png"
            crops[idx].save(f)
            t0 = time.perf_counter()
            hyp = subprocess.run(["tesseract", str(f), "stdout", "-l", "rus", "--psm", "7"],  # noqa: S603,S607
                                 capture_output=True, text=True).stdout.strip()
            rows.append({"fragment": fid, "line": idx, "ref": ref, "hyp": hyp,
                         "cer": cer(ref, hyp), "seconds": time.perf_counter() - t0})
    c, s = [r["cer"] for r in rows], [r["seconds"] for r in rows]
    trocr = {(r["fragment"], int(r["line"])): float(r["cer"])
             for r in csv.DictReader(open(ROOT / "results" / "poc_lines.csv", encoding="utf-8"))}
    pairs = [(trocr[(r["fragment"], r["line"])], r["cer"]) for r in rows if (r["fragment"], r["line"]) in trocr]
    summary = {"engine": ver, "lang": "rus", "psm": 7, "lines": len(rows),
               "fragments": len({r["fragment"] for r in rows}),
               "mean_line_cer": statistics.mean(c), "median_line_cer": statistics.median(c),
               "usable_share_cer_le_0.30": sum(x <= 0.30 for x in c) / len(c),
               "latency_p50_s": percentile(s, 0.5), "latency_p95_s": percentile(s, 0.95),
               "paired_lines_with_trocr": len(pairs),
               "trocr_better_lines": sum(t < q for t, q in pairs),
               "tesseract_better_lines": sum(q < t for t, q in pairs),
               "trocr_mean_cer_same_lines": statistics.mean(t for t, _ in pairs) if pairs else None}
    out = ROOT / "results" / "baseline_tesseract.json"
    json.dump({"summary": summary, "lines": rows}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
