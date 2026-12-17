"""Experiment E-2 (Assignment 4): does the integrated pipeline give the same rule findings on recognized
text as on the reference text, and what does the human-review gate cost?

Input: the TrOCR output of PoC-1 (results/poc_lines.csv: 105 lines, 22 fragments; recognized text and raw
confidence), the Platt calibration (results/calibration.json, fitted with leave-one-fragment-out CV) and the
current rule set. Reference findings come from the same rules on the reference text (src/line_labels).
A finding matches when rule ID and line number agree (page-level rules: rule ID only).

Calibration note: the calibrator was fitted on these same 105 lines, so the gating rows at tau < 1 are
optimistic (no held-out data yet, see PB-11); the tau = 1.0 row does not depend on it.
Output: results/rules_on_ocr.json
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from line_labels import LABELS  # noqa: E402

from trustlog.calibration import Calibrator  # noqa: E402
from trustlog.rules import RuleEngine, RuleLine  # noqa: E402
from trustlog.trust import gate_and_check  # noqa: E402

TAUS = [1.0, 0.5, 0.3, 0.2, 0.1, 0.05]


def key(f):
    return (f.rule_id, f.line_no)


def main():
    eng = RuleEngine(ROOT / "trustlog" / "rules" / "rules.yaml")
    cal = Calibrator.load(ROOT / "results" / "calibration.json", "trocr:kazars24/trocr-base-handwritten-ru")
    ocr = {}
    for r in csv.DictReader(open(ROOT / "results" / "poc_lines.csv", encoding="utf-8")):
        ocr.setdefault(r["fragment"], []).append(
            (int(r["line"]), r["hyp"], cal(float(r["confidence"])), float(r["cer"]) <= 0.30))

    ref_f, ocr_f = set(), set()
    per_rule_ref, per_rule_ocr = Counter(), Counter()
    for fid in sorted(ocr):
        ref_lines = [RuleLine(i, LABELS[fid][i], 1.0) for i, *_ in sorted(ocr[fid])]
        ocr_lines = [RuleLine(i, h, 1.0) for i, h, *_ in sorted(ocr[fid])]
        for f in eng.run(ref_lines):
            ref_f.add((fid, *key(f)))
            per_rule_ref[f.rule_id] += 1
        for f in eng.run(ocr_lines):
            ocr_f.add((fid, *key(f)))
            per_rule_ocr[f.rule_id] += 1
    both = ref_f & ocr_f
    agreement = {"reference_findings": len(ref_f), "ocr_findings": len(ocr_f), "matched": len(both),
                 "recall_of_reference_findings": len(both) / len(ref_f) if ref_f else None,
                 "share_of_ocr_findings_also_on_reference": len(both) / len(ocr_f) if ocr_f else None,
                 "per_rule_reference": dict(sorted(per_rule_ref.items())),
                 "per_rule_ocr": dict(sorted(per_rule_ocr.items()))}

    gating = []
    n = sum(len(v) for v in ocr.values())
    for tau in TAUS:
        esc = auto = auto_bad = 0
        for fid, rows in ocr.items():
            lines = [RuleLine(i, h, c) for i, h, c, _ in sorted(rows)]
            _, escalated = gate_and_check(lines, eng, tau)
            esc += len(escalated)
            for i, _, c, usable in rows:
                if i not in escalated:
                    auto += 1
                    auto_bad += not usable
        gating.append({"tau": tau, "escalated_lines": esc, "escalation_rate": esc / n,
                       "auto_accepted_lines": auto, "auto_accepted_unusable": auto_bad,
                       "precision_of_auto_accepted": (auto - auto_bad) / auto if auto else None})
    out = {"rules_version": eng.version, "calibrator": cal.source, "n_lines": n, "n_fragments": len(ocr),
           "rule_agreement": agreement, "gating": gating}
    (ROOT / "results" / "rules_on_ocr.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
