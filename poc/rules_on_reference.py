"""Run the rule set on the reference transcriptions of the 22 labelled fragments (line by line, as the
pipeline does with confident text). On correct text every finding is either a real issue of the log or a
false alarm; each one is listed for manual review. Output: results/rules_on_reference.json"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "src")]
from line_labels import LABELS  # noqa: E402

from trustlog.rules import RuleEngine, RuleLine  # noqa: E402


def main():
    eng = RuleEngine(ROOT / "trustlog" / "rules" / "rules.yaml")
    per_rule, items = Counter(), []
    n_lines = 0
    for fid in sorted(LABELS):
        lines = [RuleLine(i, t, 1.0) for i, t in sorted(LABELS[fid].items())]
        n_lines += len(lines)
        for f in eng.run(lines):
            per_rule[f.rule_id] += 1
            items.append({"fragment": fid, "line": f.line_no, "rule": f.rule_id, "evidence": f.evidence})
    out = {"rules_version": eng.version, "n_fragments": len(LABELS), "n_lines": n_lines,
           "findings_total": sum(per_rule.values()), "findings_per_rule": dict(sorted(per_rule.items())),
           "findings": items}
    (ROOT / "results" / "rules_on_reference.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "findings"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
