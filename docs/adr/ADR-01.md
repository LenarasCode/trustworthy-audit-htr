# ADR-01. Confidence-gated escalation of uncertain lines

**Status.** Accepted (Week 3); evidence from PoC-1 in Section 6

**Issue.** Recognition is imperfect (zero-shot line CER 0.47 on the 105 development lines, PA1). Rules applied to wrong text raise false alarms: in prior work the unclear-word rule fired 177 times on model output and 47 times on the reference text. How should uncertain text reach the rules and the reviewer?

**Linked requirements.** FR-04, FR-05, BR-01, BR-03, NFR-07, SP-06

## Options and evaluation (1 = poor, 3 = good)

| Option | Precision of flags (NFR-07) | Reviewer load | Law and BR-01 (SP-06) | Effort | Total |
|---|---|---|---|---|---|
| A. Run rules on all text, flag everything | 1 | 1 | 3 | 3 | 8 |
| B. Gate by line confidence: below τ → TRUST-01 review item; rules on uncertain lines marked “uncertain” | 3 | 2 | 3 | 2 | 10 |
| C. Let an LLM judge each entry with the regulation in context | 2 (hallucination risk) | 2 | 1 (automated judgement; data leaves the site if hosted) | 1 | 6 |

- **Decision.** Option B. Every line below τ becomes a review item; nothing is dropped. Page-level rules are judged on confident text only, so a missing word on an unreadable line does not become a compliance finding.
- **Trade-offs.** More review items than option A on bad scans; τ must be calibrated (PB-14) and the gate is only as good as the confidence signal, which PoC-1 tests.
- **Consequences.** Flags carry gating = confident | uncertain; the panel colours uncertain rows; S4 is testable (AT-04). If confidence proves weak, the gate stays and τ is raised (more human review), not removed.
