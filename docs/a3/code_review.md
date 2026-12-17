# Structured self-review: PR #57 (Celery job runner, PB-12)

Individual project, so the review is a documented self-review against a fixed checklist, done after a pause
and with the change re-run in failure conditions. Review comments are on the pull request:
https://github.com/LenarasCode/trustworthy-audit-htr/pull/57 (review 6399848938).

## Checklist

| Area | Question | Result |
| --- | --- | --- |
| Correctness | Normal path processes a document end to end? | Yes: AT-13 (Redis + worker), AT-25 (eager) |
| Failure handling | What happens when the broker, DB or store is unavailable? | **F-1**: broker down left the document `queued` |
| Interfaces | Do both runners share one port? | Yes, `submit(doc_id, key, actor, fragment_id)` |
| Data in messages | Does anything large or secret cross the broker? | Only the SHA-256 key (was 380 kB image) |
| Idempotency | Is a redelivered task safe? | Yes, a `done` document is skipped |
| Configuration | Can settings change without code? | Env vars; worker needs restart (**F-2**) |
| Security | Secrets, injection, exposure | Broker without password (**F-4**) |
| Style and static checks | Lint enforced in CI? | No (**F-5**): 43 findings, not checked |
| Tests | New behaviour covered, failure cases too? | Normal path yes; failure path no (F-1) |

## Findings and decisions

| ID | Severity | Finding | Decision | Verification |
| --- | --- | --- | --- | --- |
| F-1 | high | Broker unavailable: HTTP 500, document stays `queued`, no audit record. Reproduced: 500 after 0.7 s, row `(1, 'queued', '')`. | Fixed: catch queue errors, mark `failed`, audit `document.failed`, HTTP 503. | New test AT-26 (broker port with nothing listening) |
| F-2 | low | Worker context cached per process; config change needs restart. | No change: the model must load once (AD-02); documented. | – |
| F-3 | low | Failed documents return normally, so Celery marks the task successful. | No change: document status + audit log are the source of truth; deterministic failures are not retried; transient ones raise `TransientError`. | AT-25, AT-26 |
| F-4 | info | Default broker URL has no password. | Deferred to PB-18 (compose sets a Redis password; broker only on the internal network). | Compose file |
| F-5 | medium | No lint gate; 43 ruff findings (ambiguous names, long lines, `zip` without `strict`, one SQL f-string in a test). | Fixed: `ruff.toml` (incl. bandit-style `S` rules), CI job `lint` before tests; code fixed. Decision not to change: PoC scripts that produced committed results stay byte-identical (E501/B905/B007 ignored only in `poc/`). The SQL f-string in a test picks one of two constant fragments; the value is a bound parameter (`noqa: S608` with reason). | `ruff check .` = All checks passed; CI job `lint` |
