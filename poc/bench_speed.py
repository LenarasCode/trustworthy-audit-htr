"""PB-21: CPU speed of the recognizer under three settings, same lines, same threads (re-run of PoC-1 C4).

Settings: S0 = PoC-1 (float32, 64 new tokens); S1 = float32, 40 new tokens; S2 = int8 dynamic quantization,
40 new tokens. Lines that use the whole token budget are counted as truncated, so a shorter limit is only
accepted if it truncates nothing that S0 did not (and the CER change stays <= 0.02).
Usage (Colab CPU runtime, like PoC-1):  python poc/bench_speed.py --threads 2 --lines 48
Output: results/bench_speed.json
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "poc")]
from metrics import cer, percentile  # noqa: E402
from poc_confidence import load_lines  # noqa: E402

SETTINGS = {"S0_fp32_64": dict(quantize=False, max_new_tokens=64),
            "S1_fp32_40": dict(quantize=False, max_new_tokens=40),
            "S2_int8_40": dict(quantize=True, max_new_tokens=40)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--lines", type=int, default=48, help="first N labelled lines (multiple of 8)")
    ap.add_argument("--model", default="kazars24/trocr-base-handwritten-ru")
    args = ap.parse_args()
    import torch
    from trustlog.recognizer.trocr import TrOCRRecognizer
    items = load_lines()[: args.lines]
    out = {"threads": args.threads, "n_lines": len(items), "model": args.model,
           "machine": {"python": platform.python_version(), "processor": platform.processor() or platform.machine(),
                       "torch": torch.__version__}, "settings": {}}
    for name, opt in SETTINGS.items():
        rec = TrOCRRecognizer(args.model, batch_size=8, device="cpu", threads=args.threads, **opt)
        rec.recognize([items[0]["image"]])  # warm-up
        per_line, cers, truncated = [], [], 0
        for i in range(0, len(items), 8):
            chunk = items[i:i + 8]
            t0 = time.perf_counter()
            res = rec.recognize([it["image"] for it in chunk])
            dt = time.perf_counter() - t0
            per_line += [dt / len(chunk)] * len(chunk)
            cers += [cer(it["ref"], r.text) for it, r in zip(chunk, res, strict=True)]
            truncated += sum(n >= opt["max_new_tokens"] for n in getattr(rec, "last_token_counts", []))
        out["settings"][name] = {"p50_s_per_line": percentile(per_line, 0.5), "p95_s_per_line": percentile(per_line, 0.95),
                                 "mean_cer": sum(cers) / len(cers), "truncated_lines": truncated, "page_25_lines_s": 25 * percentile(per_line, 0.5)}
        print(name, json.dumps(out["settings"][name]))
        del rec
    base = out["settings"]["S0_fp32_64"]
    for k, v in out["settings"].items():
        v["speedup_vs_S0"] = base["p50_s_per_line"] / v["p50_s_per_line"]
        v["cer_change_vs_S0"] = v["mean_cer"] - base["mean_cer"]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "bench_speed.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
