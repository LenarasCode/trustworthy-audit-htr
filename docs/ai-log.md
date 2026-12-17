# AI log

**Tool:** Claude (Anthropic), used through claude.ai. No other AI tool was used.

**Rule of use:** the AI proposes; the student checks every claim, number and reference against its source and decides what stays. No measured value in this repository was produced by the AI: all CER/WER values and flag counts come from the scripts and result files in `results/`.

## Log

| Date | Key prompt | What the AI produced | Parts affected | What the student checked or changed |
| --- | --- | --- | --- | --- |
| 2026-10-24 | Prepare first-stage repository materials against the committee requirements and the supervisor's five comments (summary) | Drafts of project documents, results table, PlantUML diagrams, tests, CI workflow, CONTRIBUTING and DATA_USE drafts | Pre-defense package (docs/, tests/, .github/) | Reviewed by the student; details of the check were not logged at the time |
| 2026-11-02 | Review the reworded thesis title in Kazakh and English (summary) | Language check and an English/Kazakh variant | Title in README and reports | Title agreed with the supervisor |
| 2026-11-24 | Rebuild the journal manuscript in the IJIES template using the cross-validation results (summary) | Manuscript text, tables and figures from result files, reference list | Journal manuscript (not part of the course assessment) | Reviewed by the student; details of the check were not logged at the time |
| 2026-12-12 | Write PA1 (problem definition, related work, baseline, scope, success criteria) from the assignment brief (summary) | Draft PA1 report: structure, English text, search and check of sources and DOIs, comparison matrix, effort split, success targets | PA1 report | Student reviewed the criteria, effort split and targets and adjusted them |
| 2026-12-14 | «привет мне нужно сейчас сделать ассаймент скажи какие тебе данные нужны от мпеня и приступим этот предмет подразумевает работу по етме дипломки моей вот моя тема и делаю я в соло» | Software Architecture Assignment 1: quality attributes table (12 rows), 8 decision explanations, C4 Container diagram in PlantUML | Assignment 1 report (APO 3215), `trustlog_c4_container.puml` | Student provided the diploma materials and the instructor name, asked for formatting changes (Times New Roman, centred tables and headings, purple diagram) |
| 2026-12-14 | «теперь так же по теме моей лдипломки нужно сделать вот этот ассаймент» (PA1 brief attached) | Finalised the PA1 draft: filled open items, new title page and formatting | PA1 report | Student supplied the Week 1 feedback (supervisor: progress good, model needs improvement; no written feedback from the course instructor yet) and confirmed instructor consent to reuse pre-defense material |
| 2026-12-14 | «доска задач у меня нету и мд файла тоже нету надо чтобы ты сделал» | This file, updated `project-management/tasks_v2.csv`, issues T-01–T-27 with labels, GitHub Projects board https://github.com/users/LenarasCode/projects/1 | `docs/ai-log.md`, `project-management/`, GitHub issues | Student reviews and merges the pull request |

## Verification notes

- References in the PA1 report are checked by opening each DOI or URL before submission.
- "Unknown" in the PA1 comparison matrix means the cited source did not give the evidence; it was not guessed.
- Measured values (CER, WER, flag counts) quoted in reports are taken from `results/` and the README results table; they are prior work (before 7 December 2026).

## Assignment 2 (Weeks 3-4)

| Date | Key prompt | What the AI produced | Parts affected | What the student checked or changed |
| --- | --- | --- | --- | --- |
| 2026-12-18 | «Develop an implementation-ready design for your approved graduation project, building on the results of Assignment 1... тема та же делай все можешь пушить в гитхаб сам» (Assignment 2 brief attached) | SRS, backlog, acceptance tests, traceability, risk register, evaluation protocol, C4/UML views, ADR-01..04, standards and national requirements, plan and sprint; code of `trustlog/`, tests, CI, PoC-1 script | Assignment 2 report; `trustlog/`, `tests/`, `poc/`, `docs/adr/`, `docs/a2/`, `project-management/` | Student ran the tests and PoC-1 in Google Colab (24 passed; results committed unchanged), gave the network/compute constraints, reviewed the report |
| 2026-12-18 | «мне нужно чтобы ты сам замерджил ... не давай инструкцию по добавлению на доску а сделай сам» | Backlog issues PB-01..PB-21 added to the board; PoC results written into the report and backlog (PB-21) | Board, report Sections 4, 7, 8 | Student reviewed the PoC numbers; at her request Claude merged pull request #50 and placed the board items in her GitHub session (built-in browser) |

## Assignment 3 (integrated release)

| Date | Key prompt | What the AI produced | Parts affected | What the student checked or changed |
| --- | --- | --- | --- | --- |
| 2026-12-18 | «ссылку дай на гитхаб ... и сделай вот эти асики тоже тема та же» (Assignments 3 and 4 attached) | PB-13, PB-14, PB-21, PB-09, PB-12, PB-18 code and tests; CI stages; structured review of #57 and its fixes; release notes | `trustlog/`, `tests/`, `poc/`, `.github/`, Docker files, `docs/a3/` | Student set the constraints (push from her account, no fabricated data), reviews the report and the release |

## Assignment 4 (testing and evaluation)

| Date | Key prompt | What the AI produced | Parts affected | What the student checked or changed |
| --- | --- | --- | --- | --- |
| 2026-12-18 | Same request as Assignment 3 («сделай вот эти асики тоже») | OWASP tests ST01–ST10 (written before the fixes), fixes S-01…S-04, CI security job; rule fixes D-02…D-04 after the rule run on reference text; boundary tests BT-01…BT-10 and fix D-06; Tesseract baseline and fragment-grouped bootstrap; experiment E-2 (rules on TrOCR output, gating cost); replay recognizer for the pilot; test matrix from JUnit; issue log, security record, evaluation, efficiency analysis, risk update, pilot kit | `tests/`, `trustlog/web.py`, `trustlog/rules/`, `trustlog/recognizer/stub.py`, `poc/`, `tools/`, `docs/a4/`, `project-management/` | _to be filled by the student: what was re-run, read and changed_ |

Not done by the AI and left to the student: the user pilot (real participants), actual person-hours, the
GitHub release/tag, the speed measurement on the target CPU (Colab), and the TrOCR runs (model hub blocked
in the AI environment). All numbers in `docs/a4/` come from scripts in `poc/` and files in `results/`.
