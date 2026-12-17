"""PoC-1: can TrOCR's own confidence drive escalation, and is CPU inference fast enough?

Pre-registered in poc/README.md (question, data, metrics, thresholds) before the first run.

Usage:
  pip install -r requirements-model.txt
  python poc/poc_confidence.py --threads 2 [--model kazars24/trocr-base-handwritten-ru]
Outputs: results/poc_confidence.json (summary), results/poc_lines.csv (one row per line).
"""
import argparse
import csv
import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "poc")]

from PIL import Image  # noqa: E402

from metrics import (auroc, bootstrap_ci, cer, choose_tau, ece, percentile,  # noqa: E402
                     precision_coverage)

USABLE_CER = 0.30          # a line is "usable" if CER <= 0.30 (pre-registered)
TARGET_PRECISION = 0.80    # S3 / BR-03
CRIT_AUROC = 0.75
CRIT_COVERAGE = 0.20
CRIT_P95_LINE_S = 2.4      # 25-line page in <= 60 s (NFR-01)


def load_lines():
    from line_labels import LABELS
    from line_pipeline import segment_lines_wide
    items = []
    for fid in sorted(LABELS):
        crops = segment_lines_wide(Image.open(ROOT / "dataset" / "images" / f"{fid}.jpg").convert("RGB"), fid)
        for idx, ref in sorted(LABELS[fid].items()):
            if idx < len(crops):
                items.append({"fragment": fid, "line": idx, "ref": ref, "image": crops[idx]})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="kazars24/trocr-base-handwritten-ru")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--batch", type=int, default=8)
    args = ap.parse_args()

    import torch
    torch.set_num_threads(args.threads)
    from trustlog.recognizer.trocr import TrOCRRecognizer

    items = load_lines()
    t_load = time.perf_counter()
    rec = TrOCRRecognizer(args.model, batch_size=args.batch, device="cpu")
    load_s = time.perf_counter() - t_load
    rec.recognize([items[0]["image"]])  # warm-up, excluded from timing

    per_line_s = []
    for i in range(0, len(items), args.batch):
        chunk = items[i:i + args.batch]
        t0 = time.perf_counter()
        res = rec._batch([it["image"].convert("RGB") for it in chunk])
        dt = time.perf_counter() - t0
        for it, r in zip(chunk, res):
            it.update(hyp=r.text, conf=r.confidence, cer=cer(it["ref"], r.text), batch_s=dt, n_in_batch=len(chunk))
            per_line_s.append(dt / len(chunk))

    conf = [it["conf"] for it in items]
    usable = [int(it["cer"] <= USABLE_CER) for it in items]
    frags = sorted({it["fragment"] for it in items})
    # tau is chosen on half of the fragments and checked on the other half (no selection on test data)
    split_a = {f for k, f in enumerate(frags) if k % 2 == 0}
    A = [i for i, it in enumerate(items) if it["fragment"] in split_a]
    B = [i for i, it in enumerate(items) if it["fragment"] not in split_a]
    tau = choose_tau([conf[i] for i in A], [usable[i] for i in A], TARGET_PRECISION)
    prec_b, cov_b = precision_coverage([conf[i] for i in B], [usable[i] for i in B], tau) if tau is not None else (float("nan"), 0.0)

    au = auroc(conf, usable)
    au_ci = bootstrap_ci(lambda idx: auroc([conf[i] for i in idx], [usable[i] for i in idx]), len(items))
    summary = {
        "question": "Does TrOCR per-line confidence separate usable lines (CER<=0.30) from unusable ones, and is CPU latency acceptable?",
        "model": args.model, "threads": args.threads, "batch": args.batch,
        "machine": {"python": platform.python_version(), "processor": platform.processor() or platform.machine(),
                    "torch": torch.__version__},
        "n_lines": len(items), "n_fragments": len(frags),
        "mean_line_cer": sum(it["cer"] for it in items) / len(items),
        "usable_share": sum(usable) / len(items),
        "auroc": au, "auroc_95ci": au_ci,
        "ece_usable_vs_conf": ece(conf, usable),
        "tau_selected_on_split_A": tau, "precision_on_split_B": prec_b, "coverage_on_split_B": cov_b,
        "latency_per_line_s": {"p50": percentile(per_line_s, 0.5), "p95": percentile(per_line_s, 0.95)},
        "estimated_25_line_page_s": 25 * percentile(per_line_s, 0.5),
        "model_load_s": load_s,
        "criteria": {"auroc>=0.75": au >= CRIT_AUROC,
                     "precision_B>=0.80": (prec_b == prec_b) and prec_b >= TARGET_PRECISION,
                     "coverage_B>=0.20": cov_b >= CRIT_COVERAGE,
                     "p95_line_latency<=2.4s": percentile(per_line_s, 0.95) <= CRIT_P95_LINE_S},
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "poc_confidence.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(ROOT / "results" / "poc_lines.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["fragment", "line", "ref", "hyp", "confidence", "cer", "usable", "batch_seconds", "lines_in_batch"])
        for it, u in zip(items, usable):
            w.writerow([it["fragment"], it["line"], it["ref"], it["hyp"], f"{it['conf']:.4f}", f"{it['cer']:.4f}", u,
                        f"{it['batch_s']:.3f}", it["n_in_batch"]])
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
