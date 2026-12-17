# Pilot evaluation protocol (to be run by the student)

**Goal.** Check that intended users can complete the review workflow (WF-1) with TrOCR output and that
review with TrustLog is not slower or less accurate than reading the scan alone.

**Participants.** 2–3 people close to the intended role (geology students, a geologist from the practice
site, or the supervisor). Not the author. Each signs `consent.md`; names are replaced by P1, P2, P3 in all
files. No personal data is stored beyond the role and years of experience.

**Data.** Anonymized fragments from the repository (`dataset/images`), the same ones as PoC-1. Each
participant reviews **4 fragments**: 2 with TrustLog (condition A) and 2 from the scan image only,
typing the text into a sheet (condition B). The order of conditions alternates between participants
(P1: A then B; P2: B then A; P3: A then B) so that learning does not favour one condition.

**Set-up.** On the student's laptop: `TRUSTLOG_RECOGNIZER=replay python -m trustlog serve`. The `replay`
recognizer shows the real TrOCR output recorded in PoC-1 (`results/poc_lines.csv`) with its calibrated
confidence, so the 1.4 GB model is not needed; provenance shows `replay:trocr:…` (test AT-27). Do **not**
use the `oracle` recognizer: it shows the reference text and would make the pilot meaningless. The student
uploads the fragments as clerk before the session, using the fragment ID as `fragment_id`. One reviewer
account per participant (`python -m trustlog add-user P1 reviewer <password>`). A 3-minute demo before the first task.

**Tasks (task cards in `tasks.md`).**
1. T1 Log in and open the review queue.
2. T2 For one fragment, correct or confirm every line so that the text matches the scan.
3. T3 Decide every open flag on that fragment (accept / reject with a comment).
4. T4 Verify the audit chain (admin view) — performed by the student, not timed.

**Collected metrics (one row per participant × fragment in `pilot_results.csv`).**
* time on task in seconds (stopwatch, from opening the fragment to the last decision);
* task success (1 if finished without help, 0.5 with one hint, 0 if abandoned);
* final text CER against the reference (computed by `score_pilot.py`);
* number of flag decisions and agreement with the author's reference decisions;
* errors observed (free text) and SUS questionnaire (10 items, 1–5) after condition A.

**Analysis.** `python docs/a4/pilot/score_pilot.py docs/a4/pilot/pilot_results.csv` prints per-condition
medians and the SUS score. With 2–3 participants the results are descriptive only; no significance test.

**Limitations to state in the report.** Very small sample; participants are not the enterprise's
responsible staff; the author is present; fragments are short; the CPU model is slow, so recognized text
may be pre-computed (this must be said).

**Ethics and data.** Only repository data that the data owner allowed for the diploma (see DATA_USE.md).
Consent before the session; the participant may stop at any time; screen recordings are not made.
