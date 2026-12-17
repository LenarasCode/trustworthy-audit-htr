"""Turn pytest JUnit XML files into the test-result matrix of Assignment 4 (docs/a4/test_matrix.csv).

    python tools/junit_to_matrix.py results/junit-sqlite.xml results/junit-postgresql.xml

The requirement and kind of each test come from the ID in its name (AT-xx, ST-xx, BT-xx, D-xx, R-xx);
the expected behaviour is the test name in words; the actual result is taken from the XML.
"""

import csv
import re
import sys
import xml.etree.ElementTree as ET  # noqa: S405 - parses our own pytest output
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AT_REQ = {
    r["ID"]: r["Requirement"]
    for r in csv.DictReader(open(ROOT / "project-management" / "acceptance_tests.csv", encoding="utf-8"))
}
ST_REQ = "NFR-05 (security), OWASP Top 10"
KINDS = [
    (r"^test_(AT\d+(?:_AT\d+)*)_", "acceptance"),
    (r"^test_(ST\d+)_", "security"),
    (r"^test_(BT\d+)_", "boundary / failure"),
    (r"^test_(D\d+)_", "regression"),
    (r"^test_(R\d+)_", "rule unit"),
]


def classify(name):
    for pat, kind in KINDS:
        m = re.match(pat, name)
        if m:
            ids = m.group(1).split("_")
            if kind == "acceptance":
                req = "; ".join(AT_REQ.get(f"AT-{i[2:]}", "") for i in ids)
            elif kind == "security":
                req = ST_REQ
            elif kind == "regression":
                req = "defect " + ids[0][0] + "-" + ids[0][1:]
            elif kind == "rule unit":
                req = "FR-05 (rule " + ids[0][0] + "-" + ids[0][1:] + ")"
            else:
                req = "NFR-02 / NFR-05 (robustness)"
            label = ", ".join(i[:2] + "-" + i[2:] if i[:2] in ("AT", "ST", "BT") else i[0] + "-" + i[1:] for i in ids)
            return label, kind, req, name[m.end() :]
    return "", "unit", "supporting", name[len("test_") :]


def main(paths):
    rows = OrderedDict()
    for p in paths:
        backend = Path(p).stem.replace("junit-", "")
        for tc in ET.parse(p).getroot().iter("testcase"):  # noqa: S314
            key = (tc.get("classname"), tc.get("name"))
            status = "passed"
            msg = ""
            for tag in ("failure", "error", "skipped"):
                el = tc.find(tag)
                if el is not None:
                    status = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                    msg = (el.get("message") or "")[:120]
            rows.setdefault(key, {})[backend] = (status, msg, float(tc.get("time", 0)))
    backends = [Path(p).stem.replace("junit-", "") for p in paths]
    out = ROOT / "docs" / "a4" / "test_matrix.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "Test ID",
                "Kind",
                "Requirement / defect",
                "Expected behaviour",
                "Test (file::function)",
                *[f"Actual ({b})" for b in backends],
                "Result",
            ]
        )
        for (cls, name), res in rows.items():
            tid, kind, req, words = classify(name)
            actual = []
            for b in backends:
                st, msg, t = res.get(b, ("not run", "", 0))
                actual.append(f"{st} ({t:.2f} s)" + (f": {msg}" if msg and st != "passed" else ""))
            sts = {res.get(b, ("not run",))[0] for b in backends}
            result = (
                "PASS"
                if sts <= {"passed"}
                else ("PASS (skip on some backend)" if sts <= {"passed", "skipped"} else "FAIL")
            )
            w.writerow([tid, kind, req, words.replace("_", " "), f"{cls.split('.')[-1]}::{name}", *actual, result])
    print(f"{len(rows)} tests -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
