# Evaluation against baseline and success criteria (Assignment 4)

Evaluated release: `main` after PR #72 (see the report for the exact commit). Protocol:
`docs/a2/evaluation_protocol.md` (pre-registered in Assignment 2). All numbers below are produced by
scripts in `poc/` from files in `results/`; nothing was typed in by hand.

## Protocol changes (declared before reading the results)

1. **No held-out set yet.** PB-11 (second annotator, held-out pages) depends on the data owner and is not
   done, so every recognition number is on the **105 development lines of 22 fragments** used in PoC-1.
   These are preliminary results, not a validation of S1. The calibrator was fitted on the same lines
   (leave-one-fragment-out CV for its ECE), so calibrated gating figures are optimistic.
2. **Expert labels for flags do not exist.** S3 (flag precision/recall against an expert) cannot be
   measured. It is replaced by two proxies: (E-1) findings on the *reference* text, each reviewed by the
   author as true issue or false alarm; (E-2) agreement of findings on *recognized* text with findings on
   reference text.
3. **Baselines.** Tesseract 5.3.4 (rus, single-line mode) on the same crops replaces the 27-fragment page
   baseline of prior work, so both engines see identical input. Kraken was not run (not installable in the
   time box; listed as remaining work).
4. **Machine.** TrOCR numbers come from the student's Colab CPU run (2 vCPU); Tesseract timing from the
   2-vCPU cloud workspace. Times are comparable in order of magnitude only.

## Experiments

| ID | Question | Data | Script | Output |
| --- | --- | --- | --- | --- |
| E-1 | How many findings do the rules raise on correct text, and which are false alarms? | 105 reference lines | `poc/rules_on_reference.py` | `results/rules_on_reference*.json` |
| E-2 | Do findings on TrOCR output match findings on reference text? What does the gate cost? | 105 TrOCR lines + calibration | `poc/rules_on_ocr.py` | `results/rules_on_ocr.json` |
| E-3 | Is TrOCR better than a classical OCR baseline on the same lines? | 105 lines | `poc/baseline_tesseract.py`, `poc/compare_bootstrap.py` | `results/baseline_tesseract.json`, `results/comparison_bootstrap.json` |
| E-4 | Does the integrated system behave correctly end to end? | tests, CI, Docker stack | `pytest`, CI | `docs/a4/test_matrix.csv`, CI runs |

## Comparison table

| Metric | Baseline / target | Measured | Difference | Interpretation |
| --- | --- | --- | --- | --- |
| Mean line CER, TrOCR (S1) | ≤ 0.35; below baselines | 0.485 (dev lines) | +0.135 over target | **Fails** S1 on dev lines; fine-tuning and held-out set still needed |
| Mean line CER, Tesseract (baseline) | – | 0.930 | TrOCR − Tesseract = −0.445, 95% CI (−0.485, −0.405) | TrOCR clearly better (CI excludes 0); Tesseract is not usable on this handwriting |
| Usable lines (CER ≤ 0.30) | – | TrOCR 10/105 (9.5%); Tesseract 0/105 | +9.5 points | Even the better engine leaves most lines for a person |
| Lines where TrOCR beats Tesseract | – | 103 of 105 | – | Consistent across fragments |
| Confidence ranking, AUROC (C1) | ≥ 0.75 | 0.787 raw (CI 0.615–0.922); 0.69 after calibration (LOFO CV) | +0.04 / −0.06 | Ranking is informative but fragile; used only to order the queue |
| ECE (S5) | ≤ 0.15 | 0.633 raw → 0.053 calibrated (LOFO CV) | −0.10 below target | **Meets** S5 after calibration (dev data, optimistic) |
| Precision of auto-accepted lines (C2) | ≥ 0.80 | best 0.33 (τ = 0.2, 12 lines); 0.0 at τ = 0.3 | −0.47 | **Fails**: no τ allows automatic acceptance → default τ = 1.0 |
| Lines below τ escalated (S4) | 100% | 100% (AT-04, BT-01, BT-02; E-2: 105/105 at τ = 1.0) | 0 | **Meets** |
| Findings on reference text (E-1) | as few false alarms as possible | 63 (v0.3.0) → 31 after D-02..D-04 | −32 (−51%) | Fixes removed half the false alarms; R-01 on mid-description fragments remains (O-3) |
| Reference findings also raised on OCR text (E-2) | – | 31/31 (100%) | – | Nothing found on correct text is lost… |
| Share of OCR findings also on reference text (E-2) | – | 31/128 (24%) | – | …but 76% of findings on raw OCR text are noise → rules must run on human-checked text |
| Findings with evidence, rule version and reference (S6) | 100% | 31/31 (100%) | 0 | **Meets** |
| Time per line, p95 (C4 / NFR-01) | ≤ 2.4 s | TrOCR 30.3 s (Colab CPU); Tesseract 0.09 s | +27.9 s | **Fails** for TrOCR; PB-21 measurement on target CPU outstanding |
| Upload acknowledgement (NFR-01) | ≤ 1 s | < 1 s (AT-13 assertion with Redis + worker) | – | **Meets** |
| Automated tests (S7) | all green | 62 passed on PostgreSQL + Redis; 61 + 1 skip on SQLite | – | **Meets** |
| Security tests | 0 high open | 10/10 pass; bandit 0; pip-audit 0 | 6 → 0 failing | **Meets** after S-01..S-04 |
| Fresh-clone Docker run (S7) | runs in CI | CI job "docker image and compose stack" green | – | **Meets** |
| Flag precision / recall vs expert (S3) | ≥ 0.80 / ≥ 0.60 | not measured (no expert labels) | – | Open; replaced by E-1/E-2 proxies |
| User pilot (task time, success, SUS) | protocol in `docs/a4/pilot/` | **pending** | – | Must be run by the student with real participants |

## Conclusions

* **Validated** (tests and CI, reproducible): the workflow upload → recognition → gating → rules → review →
  audit works end to end on SQLite and PostgreSQL, through Celery and in Docker; every uncertain line reaches
  a person; every finding carries evidence and versions; the audit chain detects tampering; the OWASP
  findings are fixed and retested.
* **Preliminary** (development data only): TrOCR is far better than Tesseract but still fails the CER and
  speed targets; calibrated confidence is well calibrated on average but cannot select lines for automatic
  acceptance. The design answer — every line reviewed, confidence orders the queue — is supported by E-2:
  rules on unchecked OCR text would produce four times more findings than on correct text.
* **Not yet shown:** held-out accuracy (S1), expert-labelled flag quality (S3), user pilot, inference speed
  on the target server.
