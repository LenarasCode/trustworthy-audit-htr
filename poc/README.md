# PoC-1: confidence gating and CPU latency of the recognizer

Pre-registered on 2026-12-18, before the first run. Riskiest component chosen from the risk register:
R-01 (recognition too weak, every line escalated) and R-02 (confidence does not predict errors), plus R-05 (CPU too slow).

**Technical question.** Does the per-line confidence of TrOCR (geometric mean token probability) separate usable
lines from unusable ones well enough to drive escalation to a human, and is CPU inference fast enough for NFR-01?

**Data.** 105 labelled line images from 22 fragments of one real well log (`src/line_labels.py`, `dataset/images/`),
cut with `src/line_pipeline.segment_lines_wide`. Prior-work data; no training in this PoC, so no train/test leakage.

**Model.** `kazars24/trocr-base-handwritten-ru` without fine-tuning (the fine-tuned checkpoint from prior work is not
in the repository). Greedy decoding, batch 8, CPU, fixed number of threads.

**Metrics and success criteria (all must hold).**

| ID | Metric | Threshold |
| --- | --- | --- |
| C1 | AUROC of confidence for "usable line" (line CER <= 0.30) | >= 0.75 |
| C2 | Precision of auto-accepted lines on split B, with tau chosen on split A (fragments alternate A/B) | >= 0.80 |
| C3 | Share of split-B lines auto-accepted at that tau (coverage) | >= 0.20 |
| C4 | p95 recognition time per line on CPU (batched) | <= 2.4 s (25-line page <= 60 s) |

Reported in addition: mean line CER, ECE, 95% bootstrap interval of AUROC, model load time.

**Decision rule.** All pass: keep confidence gating as designed (ADR-01). C1 fails: gating cannot rely on raw confidence;
fall back to "escalate everything below the calibrated tau" with calibration (temperature scaling) or add a second
signal (dictionary hits). C4 fails: batch more, quantize (int8) or plan a GPU.

**Run.**
```
pip install -r requirements-app.txt -r requirements-model.txt
python poc/poc_confidence.py --threads 2
```
Writes `results/poc_confidence.json` and `results/poc_lines.csv`. Metric code is unit-tested in `tests/test_poc_metrics.py`.
