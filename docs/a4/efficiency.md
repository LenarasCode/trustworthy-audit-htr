# Project efficiency: planned vs actual (Assignment 4)

Sources: planned estimates from `project-management/product_backlog.csv` (Assignment 2, column "Est. h");
dates from merged pull requests and closed issues (GitHub API); CI usage from GitHub Actions runs.
**Actual person-hours must be entered by the student** (column "Actual h"): the repository records when work
was merged, not how long it took, and the AI work log does not measure the student's own time.

## Effort by backlog item (Weeks 4–8)

| Item | Planned h | Planned week | Delivered (merge) | Status | Actual h |
| --- | --- | --- | --- | --- | --- |
| PB-01…PB-08 thin slice | 19 | W4 | 17 Dec 2026 (PR #50) | done | _student_ |
| PB-13 PostgreSQL | 4 | W5 | 17 Dec (PR #51) | done | _student_ |
| PB-14 calibration, τ | 5 | W5 | 17 Dec (PR #52) | done | _student_ |
| PB-21 CPU speed-up | 5 | W5 | 17 Dec (PR #54) | partial: options coded, not measured | _student_ |
| PB-09 rules R-05…R-10 | 12 | W5–W6 | 17 Dec (PR #55) | partial: clauses pending | _student_ |
| PB-12 Celery + Redis | 5 | W6 | 17 Dec (PR #57, #58) | done | _student_ |
| PB-18 Docker, release | 6 | W6 | 17 Dec (PR #59, #60) | done; tag pending | _student_ |
| PB-19 security tests | 4 | W9 | 17 Dec (PR #65) | done as tests; ZAP pending | _student_ |
| PB-16 evaluation scripts | 10 | W8 | 17 Dec (PR #69, #70, #72, this PR) | partial: no held-out data | _student_ |
| PB-11 held-out set | 14 | W5, W7 | – | not started (data owner) | – |
| PB-10 clause lookup | 8 | W7 | – | not started (needs PB-09 clauses) | – |
| Unplanned: defects D-01…D-06, F-1, F-5, S-01…S-04 | 0 | – | 17 Dec | done | _student_ |
| **Total planned for W4–W8 (incl. PB-19)** | **92** | | | | |

Planned hours of items fully or partly delivered: 70 h of 92 h (76%); not started: 22 h (PB-11, PB-10).

**Formulas for the report** (once actual hours are entered): effort variance = actual − planned;
variance % = (actual − planned) / planned × 100; earned value EV = Σ planned h of done items + 50% of
partial items = (19 + 4 + 5 + 5 + 6 + 4) + 0.5 × (5 + 12 + 10) = 43 + 13.5 = 56.5 h (done: PB-01…08, 13, 14, 12, 18, 19; partial: PB-21, 09, 16); cost performance CPI = EV / actual h.

## Schedule

All A3 and A4 items were merged on 17 December 2026 (course Week 2), while the plan placed them in Weeks
5–8 (4 January – 31 January 2027): **3 to 6 weeks ahead** for delivered items. The items that are late are
the ones that depend on other people, not on development: PB-11 (data owner, second annotator), PB-09
clauses (supervisor), the user pilot (participants) and the speed measurement on the target server.

**Why the deviation is large.** Implementation and testing were done in a few long AI-assisted sessions
(disclosed in `docs/ai-log.md` and in the Co-Authored-By trailer of every commit). This removed most of the
coding effort the plan assumed, but not the work of checking, understanding and explaining the code, which
is moved into Week 9 (risk R-13).

## Resources and cost

| Resource | Planned | Used | Note |
| --- | --- | --- | --- |
| Compute for recognition | Colab free CPU/GPU | Colab CPU, 44.6 min for 105 lines (PoC-1) | free tier; no GPU used yet |
| CI | GitHub Actions (free for public repo) | 28 workflow runs since 17 Dec, 57.6 min wall time; 27 green, 1 failed | 0 KZT |
| Hosting / Docker | local | local + CI only | 0 KZT |
| Colab Pro (risk R-08) | 3,760 KZT exposure | 0 | not needed yet |
| AI assistant subscription | – | _student: plan and month_ | to be stated by the student |
| Code produced | – | +1,495 / −81 lines in `trustlog`, tests, poc, tools, CI and Docker since the A2 release (git diff 6b6660f..main) | 25 commits on main |

Cost in money cannot be estimated reliably beyond these items: the only real cost driver is the student's
time, and its price is not defined for a diploma project. Effort (person-hours) is therefore the main measure.

## Results vs resources

* **What the resources bought.** A working, tested, containerised workflow with 63 automated tests, a CI
  pipeline with six jobs, security fixes, a baseline comparison and two evaluation experiments.
* **What they did not buy.** Accuracy: CER is unchanged since PoC-1 (0.485) because no fine-tuning was done
  (no held-out data, no GPU run). The engineering is ahead; the research result is behind.
* **Bottlenecks.** (1) external inputs (data owner, supervisor, expert); (2) CPU inference speed, which makes
  every TrOCR experiment cost ~45 min; (3) the blocked model hub in the AI environment, which forced
  recognition runs into Colab by hand.
* **Inefficiencies observed.** A tag/release could not be created from the AI environment and must be done
  by hand; two CI failures came from environment differences (Docker health check) rather than code.
* **Improvements (evidence-based).** Batch all TrOCR runs into one Colab notebook with a fixed seed and the
  replay file as output (saves ~45 min per experiment); ask the supervisor for the clauses and an expert in
  one meeting (unblocks PB-09, PB-10, S3); run `bench_speed.py` once on a GPU Colab to decide between CPU
  optimisation and a GPU requirement (ADR-02).

## Updated schedule (Weeks 9–10)

| Priority | Work | Unblocks | Owner |
| --- | --- | --- | --- |
| 1 | Walk through all A3/A4 code; rehearse the demo (R-13) | defence | student |
| 2 | Run the pilot with 2–3 participants (`docs/a4/pilot`) | user outcomes | student |
| 3 | Run `bench_speed.py` in Colab (CPU and GPU) | NFR-01 decision, #49 | student |
| 4 | Clauses for R-01…R-10 with the supervisor | PB-09, PB-10 | student + supervisor |
| 5 | Held-out pages + second annotator; fine-tune TrOCR on dev only | S1 | student + data owner |
| 6 | Expert labels for flags; S3 | S3 | supervisor / geologist |
| 7 | ZAP baseline scan of the Docker stack | PB-19 | student |
