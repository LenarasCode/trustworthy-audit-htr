# Security testing (Assignment 4)

**Scope.** TrustLog web application and worker at the evaluated commit (Flask app, Celery worker, Docker
compose stack), its Python dependencies (`requirements-app.txt`) and the model download path. Out of scope:
the hosting server and network of the enterprise (not chosen yet), the prior-work folders.

**Environment and data.** Only the author's own test environment: pytest test clients, a local PostgreSQL 16
and Redis 7, and the CI service containers. Test data are the repository's anonymized fragment images and
synthetic payloads. No third-party system was scanned.

**Method.**
1. OWASP Top 10 (2021) threat review of each route and component; one automated test per applicable risk
   (`tests/test_security.py`, ST01–ST10), written **before** the fixes so that the failing run is evidence.
2. Static analysis: `bandit -r trustlog -ll` and ruff `S` rules (bandit rule set) in CI on every push/PR.
3. Dependency scanning: `pip-audit -r requirements-app.txt` in CI.
4. Fixes on a branch, retest of the same tests, merge only with all CI jobs green (PR #65).

**Evidence.** `results/security/owasp_tests_before.txt` (6 failed, 4 passed),
`results/security/owasp_tests_after.txt` (10 passed), `results/security/bandit.json` (2 × B615 medium) and
`bandit_after.json` (0), `results/security/pip_audit.json` (37 dependencies, 0 known vulnerabilities);
CI job "security scan (bandit, pip-audit)" on every run since PR #65.

## Results by OWASP category

| OWASP 2021 | Test | Before | Finding | Severity | Mitigation | After |
| --- | --- | --- | --- | --- | --- | --- |
| A01 Broken access control | AT-11, AT-12 (deny-by-default, lockout) | pass | – | – | – | pass |
| A01 (CSRF) | ST01, ST02 | **fail** | S-01: forms and API accept state changes without a token | high | per-session token, checked on every unsafe method | pass |
| A02 / A07 Crypto, auth | ST03 | **fail** | S-02: published default session key → cookie forged as admin | high | no default key; random key if unset; compose requires one | pass |
| A03 Injection (SQL) | ST04 | pass | ORM parameters; `' OR 1=1 --` login fails | – | – | pass |
| A03 Injection (HTML/XSS) | ST05 | fail (test defect T-1) | autoescape works; the test payload was wrong | – | test fixed | pass |
| A04 Insecure design (paths) | ST06 | pass | filename never used as a path (content-addressed store) | – | – | pass |
| A04 (resource exhaustion) | ST07, BT-07 | pass | decompression bomb and >20 MB upload refused | – | – | pass |
| A05 Misconfiguration | ST08, ST09 | **fail** / pass | S-03: no clickjacking / MIME-sniffing headers; no tracebacks leak | medium | security headers on every response | pass |
| A06 Vulnerable components | pip-audit | pass | 0 known vulnerabilities in 37 packages | – | runs in CI | pass |
| A08 Integrity | ST10, bandit B615 | **fail** | S-04: model downloaded without a pinned revision | medium | revision pinned in config and passed to the loader | pass |
| A09 Logging | AT-10, BT-10 | pass | hash-chained audit log detects edit and deletion | – | – | pass |

**Not applicable, with reason.** A10 SSRF: the application never fetches a URL supplied by a user (the only
outbound call is the pinned model download at start-up). A02 transport encryption: TLS terminates at the
enterprise reverse proxy, which is not part of this release; `TRUSTLOG_COOKIE_SECURE` is ready for it and is
listed as a deployment requirement. Dynamic scanning with OWASP ZAP (PB-19) was replaced by the targeted
tests above because no deployed instance exists yet; it stays in the Week 9–10 plan.

**Residual risks.** Rate limiting exists only for login (lockout after 5 failures); there is no global
request limit. Passwords are hashed with Werkzeug's default (scrypt), but there is no password policy. The
Redis broker relies on a password and an internal network. None of these is rated high for the pilot.
