# Evaluation protocol (fixed before experiments)

Committed in Week 4 before any held-out experiment. The commit hash of this file is written into every
evaluation result (`results/*.json`). Changes after the first held-out run are listed at the end with a reason.

## Data and provenance
- One handwritten well log of a mining enterprise, interval 254–550 m: 27 fragments in `dataset/images/`
  (`dataset/DATA_NOTES.md`). Names and addresses are cropped out.
- Development set: 105 labelled lines from 22 fragments (`src/line_labels.py`). Line breaks were placed with
  AI help and are checked by the author (PB-11). Fragments crop05b, crop16, crop23, crop24, crop26 are excluded
  (transcription does not match the image).
- Held-out set: new pages (and a second writer if available), labelled by two people in PB-11, frozen by
  `dataset/heldout/MANIFEST.sha256` before the first evaluation.

## Splits and leakage control
- Splits by fragment (new data: by page), never by line.
- Fine-tuning, calibration and the choice of tau use the development set only.
- Synthetic lines are used only for training.
- No parameter is chosen on the held-out set; the held-out set is evaluated once per model version.

## Baselines and conditions
- Tesseract 5 (rus+eng, --oem 3, best of --psm 7 / 13) and TrOCR `kazars24/trocr-base-handwritten-ru` without
  fine-tuning; same line images, same preprocessing, same metric code (`poc/metrics.py`, unit-tested).

## Metrics and thresholds (PA1 S1–S8)
| ID | Metric | Threshold | Evidence |
| --- | --- | --- | --- |
| S1 | pooled line CER on held-out | <= 0.35 and below both baselines; 95% bootstrap CI of the difference (2,000 resamples grouped by fragment) excludes 0 | results/eval_*.json |
| S2 | WER | reported | same |
| S3 | flag precision / recall vs expert labels | >= 0.80 / >= 0.60 | labels file + script |
| S4 | lines below tau escalated | 100% | AT-04 + DB check |
| S5 | ECE (10 bins) | <= 0.15 | script |
| S6 | findings with evidence | 100% | AT-08 + DB check |
| S7 | reproducibility | CI green; fresh-clone run | Actions log |
| S8 | process | board and history complete | board, PRs |

## Changes after freezing
(none yet)
