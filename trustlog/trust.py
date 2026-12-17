"""Confidence gating (FR-04, BR-03, ADR-01).

Lines with confidence >= tau are 'confident': rules run on them and their findings are marked
gating='confident'. Lines below tau are escalated: each becomes a TRUST-01 review item, and the rules
still run on them, but their findings are marked gating='uncertain' so the reviewer knows the text
itself may be wrong. Nothing is dropped silently.
"""
from dataclasses import dataclass

from .rules import Finding, RuleEngine, RuleLine


@dataclass
class GatedFinding:
    finding: Finding
    gating: str  # confident | uncertain


def gate_and_check(lines: list[RuleLine], engine: RuleEngine, tau: float) -> tuple[list[GatedFinding], list[int]]:
    confident = [ln for ln in lines if ln.confidence >= tau]
    uncertain = [ln for ln in lines if ln.confidence < tau]
    out = []
    for f in engine.run(confident):
        out.append(GatedFinding(f, "confident"))
    unc_ids = {ln.line_no for ln in uncertain}
    for f in engine.run(uncertain):
        if f.line_no in unc_ids:  # page-level rules are judged on confident text only
            out.append(GatedFinding(f, "uncertain"))
    for ln in uncertain:
        out.append(GatedFinding(Finding("TRUST-01", "1", "medium",
                                        f"Recognition confidence {ln.confidence:.2f} is below tau={tau:.2f}; "
                                        "check the line image.", ln.text or "(empty)", "BR-03 confidence gating",
                                        ln.line_no), "uncertain"))
    return out, sorted(unc_ids)
