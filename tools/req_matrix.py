"""Requirements-to-test matrix for Assignment 4: one row per requirement with every automated test that
checks it, expected result, actual result from docs/a4/test_matrix.csv (built from JUnit) and evidence.

    python tools/junit_to_matrix.py results/junit-sqlite.xml results/junit-postgresql.xml
    python tools/req_matrix.py            # -> docs/a4/requirements_test_matrix.csv
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PM = ROOT / "project-management"
tests = list(csv.DictReader(open(ROOT / "docs/a4/test_matrix.csv", encoding="utf-8")))
at_expected = {
    r["ID"]: r["Expected result"] for r in csv.DictReader(open(PM / "acceptance_tests.csv", encoding="utf-8"))
}

# requirement -> test IDs beyond the AT list of the A2 matrix (boundary, security, regression, rule units)
EXTRA = {
    "FR-01": ["BT-06", "BT-07", "BT-08", "ST-06", "ST-07"],
    "FR-03": ["AT-23", "AT-27", "ST-10"],
    "FR-04": ["AT-21", "AT-22", "BT-01", "BT-02"],
    "FR-05": ["R-05", "R-06", "R-07", "R-08", "R-09", "R-10", "BT-03", "BT-04", "BT-05", "D-02", "D-03", "D-04"],
    "FR-08": ["AT-22", "ST-01", "ST-05"],
    "FR-09": ["BT-10"],
    "NFR-01/02": ["AT-25", "AT-26"],
    "NFR-04": ["ST-01", "ST-02", "ST-03", "ST-04", "ST-08", "ST-09", "BT-09"],
    "NFR-05": ["BT-10"],
    "NFR-07": ["AT-21"],
    "NFR-08": ["AT-25"],
}
UNTESTED = {
    "FR-06": "Not implemented: needs regulation clauses from the supervisor (PB-09/PB-10);"
    "R-xx carry PENDING references.",
    "FR-10": "Not implemented (PB-15, Could); out of the A3 scope.",
    "FR-12": "Not implemented (PB-17, Week 9).",
    "NFR-10": "Measured on development lines only (E-3: CER 0.485 vs Tesseract 0.930); held-out set (PB-11) missing.",
}
MEASURED = {
    "FR-03": "E-3 (results/baseline_tesseract.json)",
    "NFR-07": "E-2 (results/rules_on_ocr.json)",
    "NFR-01/02": "PoC-1 latency (results/poc_confidence.json); speed target not met",
}


# AT-24 was written as one test file per rule; planned ATs that are checked outside pytest
ALIAS = {"AT-24": ["R-05", "R-06", "R-07", "R-08", "R-09", "R-10"]}
NOT_PYTEST = {
    "AT-14": "page time measured by PoC-1 / bench_speed.py, not a unit test (target not met)",
    "AT-16": "ZAP scan not run (no deployed instance); replaced by ST01-ST10 + bandit + pip-audit",
    "AT-17": "needs expert labels and held-out data (S3)",
    "AT-18": "needs held-out data (PB-11)",
    "AT-19": "checked by the CI job 'docker image and compose stack' (fresh build and run)",
    "AT-20": "needs regulation clauses (PB-10)",
}


# automated tests pass, but a measured target of the same requirement fails
PARTIAL = {
    "NFR-01/02": "PARTIAL: tests pass; p95 30.3 s/line vs 2.4 s target fails",
    "NFR-07": "PARTIAL: tests pass; ECE met after calibration; auto-accept precision 0.33 vs 0.80 fails",
    "FR-05": "PASS (rules); clause references pending",
}


def ids_in(cell):
    out = []
    for part in cell.replace("…", "...").split(","):
        part = part.strip()
        if part.startswith("AT-") and "..." in part:
            a, b = part.split("...")
            out += [f"AT-{i:02d}" for i in range(int(a[3:]), int(b.strip()[3:]) + 1)]
        elif part[:3] in ("AT-", "BT-", "ST-") or part.startswith("D-"):
            out.append(part)
    return out


def results_for(tid):
    rows = [t for t in tests if tid in [x.strip() for x in t["Test ID"].split(",")]]
    return rows


def main():
    out = []
    for r in csv.DictReader(open(PM / "traceability_matrix.csv", encoding="utf-8")):
        req = r["Req."]
        tids = []
        for t in ids_in(r["Test"]) + EXTRA.get(req, []):
            tids += ALIAS.get(t, [t])
        tids = list(dict.fromkeys(tids))
        runs, expected, missing = [], [], []
        for t in tids:
            rs = results_for(t)
            if not rs:
                missing.append(t)
                continue
            runs += rs
            if t in at_expected:
                expected.append(f"{t}: {at_expected[t]}")
            else:
                expected.append(f"{t}: {rs[0]['Expected behaviour']}")
        n_pass = sum(x["Result"].startswith("PASS") for x in runs)
        if runs:
            actual = f"{n_pass}/{len(runs)} automated tests pass on SQLite and PostgreSQL+Redis"
            status = "PASS" if n_pass == len(runs) else "FAIL"
            if status == "PASS" and req in PARTIAL:
                status = PARTIAL[req]
        else:
            actual, status = "no automated test", "UNTESTED"
        note = UNTESTED.get(req, "")
        if missing:
            note = (note + " " if note else "") + " ".join(
                f"{m}: {NOT_PYTEST.get(m, 'not automated')}." for m in missing
            )
        out.append(
            {
                "Requirement": req,
                "Backlog": r["Backlog"],
                "Test IDs": ", ".join(t for t in tids if t not in missing),
                "Expected result": " | ".join(expected),
                "Actual result": actual,
                "Measured evidence": MEASURED.get(req, ""),
                "Status": status,
                "Evidence": "docs/a4/test_matrix.csv; results/junit-*.xml; CI run of the release commit",
                "Untested / note": note,
            }
        )
    with open(ROOT / "docs/a4/requirements_test_matrix.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for o in out:
        print(o["Requirement"], o["Status"], o["Actual result"], "|", o["Untested / note"][:80])


if __name__ == "__main__":
    main()
