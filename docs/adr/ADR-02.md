# ADR-02. Recognizer behind a port with versioned adapters

**Status.** Accepted (Week 4)

**Issue.** The recognition model will change several times (zero-shot, fine-tuned, maybe Kraken), the 1.4 GB model cannot run in CI, and every result must say which model produced it.

**Linked requirements.** FR-03, FR-07, BR-05, NFR-08, AD-11

## Options and evaluation (1 = poor, 3 = good)

| Option | Replaceability (AD-11) | Testability in CI (NFR-08) | Traceability (FR-07) | Effort | Total |
|---|---|---|---|---|---|
| A. Call TrOCR directly inside the pipeline | 1 | 1 | 2 | 3 | 7 |
| B. Recognizer protocol + adapters (stub, oracle, TrOCR), version string per adapter | 3 | 3 | 3 | 2 | 11 |
| C. Separate recognition microservice over HTTP | 3 | 2 | 3 | 1 | 9 |

- **Decision.** Option B. The pipeline depends only on recognize() and version; the adapter is chosen by configuration.
- **Trade-offs.** One more indirection; a service boundary (option C) can still be added later behind the same port if the worker needs its own scaling.
- **Consequences.** CI runs the full workflow with the oracle adapter in seconds; PoC-1 uses the TrOCR adapter; page rows store model_version, so old results stay explainable after a model change.
