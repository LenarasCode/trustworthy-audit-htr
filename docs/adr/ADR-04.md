# ADR-04. Compliance rules as registered plug-ins with YAML parameters

**Status.** Accepted (Week 3)

**Issue.** Rules will be added and tuned through the project once the regulatory documents are fixed (C3, C4). How should rules be packaged?

**Linked requirements.** FR-05, BR-02, BR-05, NFR-09, AD-10

## Options and evaluation (1 = poor, 3 = good)

| Option | Time to add a rule (NFR-09) | Determinism (BR-02) | Learning cost | Total |
|---|---|---|---|---|
| A. If-statements inside the pipeline | 1 | 3 | 3 | 7 |
| B. Rule classes with one interface, registry decorator, parameters and version in rules.yaml | 3 | 3 | 3 | 9 |
| C. External rule engine (Drools) or own DSL | 2 | 3 | 1 | 6 |

- **Decision.** Option B. A rule is a class with id, version, severity, regulation_ref and check(); rules.yaml enables rules and sets thresholds; unknown IDs fail at start.
- **Trade-offs.** Non-programmers cannot write rules; acceptable for 10 rules maintained by the developer.
- **Consequences.** R-01…R-04 implemented and tested (AT-05…AT-08); adding R-05…R-10 touches only trustlog/rules/.
