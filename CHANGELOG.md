# Changelog

## v0.4.0 (Assignment 4, tested and evaluated release)

Changes since v0.3.0: security fixes S-01..S-04 with OWASP tests ST01-ST10 and a CI security job (#65);
rule false positives D-02..D-04 fixed, 63 -> 31 findings on reference text (#69); Tesseract baseline and
fragment-grouped bootstrap (#70, #73); boundary and failure tests BT-01..BT-10, fix D-06 (#72);
experiment E-2, replay recognizer for the user pilot (AT-27), test and requirement matrices, issue log,
security record, efficiency analysis, risk update and pilot kit in docs/a4 (#73). 63 tests.

### Known limitations
- TrOCR mean line CER 0.485 on development lines (Tesseract 0.930); no held-out set yet.
- No confidence threshold gives precision >= 0.80; default tau = 1.0 (every line reviewed).
- p95 30.3 s per line on a 2-vCPU CPU; speed options not yet measured (#49).
- User pilot prepared, not run; flag precision against an expert not measured.

## v0.3.0 (Assignment 3, integrated release)

Changes since v0.2.0 (thin slice of Assignment 2, the Midterm prototype):

| Backlog item | Change | Pull request | Tests |
| --- | --- | --- | --- |
| PB-13 | PostgreSQL 16 for schema and the whole test suite; CI matrix SQLite + PostgreSQL | #51 | all tests on both |
| PB-14 | Platt calibration of recognizer confidence (dev lines, leave-one-fragment-out CV: ECE 0.633 → 0.053); review queue ordered least-confident first | #52 | AT-21, AT-22 |
| PB-21 | TrOCR speed options (int8, token limit, threads) and benchmark script; fix D-01 | #54 | AT-23 |
| PB-09 | Rules R-05..R-10 (size and percent ranges, units, repeats, unreadable page, angles); rule run on reference text | #55 | AT-24 |
| PB-12 | Celery + Redis job runner; the job port passes the object key; fix D-05 | #57 | AT-13, AT-25 |
| review | Review of #57: broker failure → 503 + failed document (F-1); lint gate with security rules (F-5) | #58 | AT-26 |
| PB-18 | Docker image, compose stack (PostgreSQL, Redis, web, worker); CI runs the stack end to end | #59 | CI job `docker` |

### Known limitations
- Recognition: zero-shot TrOCR line CER 0.485 on development lines; default tau = 1.0, so every line goes to a person.
- Calibration fitted on 105 development lines of one log; pooled cross-validated AUROC 0.69 (raw 0.79).
- CPU speed: 25 s per line measured on a 2-vCPU Colab CPU (PoC-1); speed options of PB-21 not yet measured (#49).
- Rule clause references are "pending" until the regulatory documents are fixed with the supervisor (#40, PB-10).
- On reference text the rules raise 63 findings, mostly R-04 (word breaks, missing vocabulary) and R-01
  (fragments that start mid-description); to be measured and reduced in Assignment 4.
- No schema migrations (tables are created on start); no CSRF tokens on forms yet; single object store on disk.

### Remaining work
PB-21 measurement, PB-11 held-out set, PB-10 clause lookup, PB-16 evaluation, PB-19 security scan, PB-17 correction.

## v0.2.0 (Assignment 2)
Thin slice of WF-1 (upload, segmentation, recognizer port, gating, rules R-01..R-04, review, audit chain),
24 tests, CI, PoC-1 (#50).
