# ADR-03. Hash-chained audit log written in the business transaction

**Status.** Accepted (Week 4)

**Issue.** Auditors must trust who decided what (FR-09). How do we make the record complete and tamper-evident without new infrastructure?

**Linked requirements.** FR-09, NFR-05, SP-04, AD-06

## Options and evaluation (1 = poor, 3 = good)

| Option | Completeness | Tamper evidence | Operational cost | Total |
|---|---|---|---|---|
| A. Application log files | 1 | 1 | 3 | 5 |
| B. Database triggers writing an audit table | 3 | 1 (editable by DBA) | 2 | 6 |
| C. Audit rows with SHA-256 chain, appended in the same transaction as the change | 3 | 3 | 3 | 9 |
| D. Blockchain ledger | 2 | 3 | 1 | 6 |

- **Decision.** Option C. audit.append() is called inside the transaction of the decision; verify_chain() reports the first broken record.
- **Trade-offs.** Writes are serialized by reading the last hash; acceptable at our volume (tens of decisions per hour). A DBA can still delete the whole tail; the nightly check and an off-server copy of the last hash (planned) cover that.
- **Consequences.** AT-10 proves detection of an edit and a deletion; PostgreSQL role without UPDATE/DELETE on audit_log in deployment (Figure 5).
