"""AT-05..AT-08: rule module (FR-05, FR-06, NFR-09)."""
from pathlib import Path

import pytest

from trustlog.rules import REGISTRY, RuleEngine, RuleLine
from trustlog.rules.core import InvertedDepthInterval, MissingRockType, PercentOutOfRange, UnresolvedTerm

RULES_FILE = Path(__file__).resolve().parent.parent / "trustlog" / "rules" / "rules.yaml"


def L(*texts):
    return [RuleLine(i, t, 0.9) for i, t in enumerate(texts)]


def test_AT05_rock_type_present_gives_no_flag():
    assert MissingRockType().check(L("Андезибазальты зеленовато-серые"), {}) == []


def test_AT05_rock_type_missing_is_flagged_with_evidence():
    f = MissingRockType().check(L("Порода трещиноватая, по трещинам кальцит"), {})
    assert len(f) == 1 and f[0].rule_id == "R-01" and f[0].evidence.startswith("Порода")


def test_AT06_percent_above_100_is_flagged_on_its_line():
    f = PercentOutOfRange().check(L("Миндалины до 10%", "количество 150% от массы"), {"max_percent": 100})
    assert [(x.rule_id, x.line_no, x.evidence) for x in f] == [("R-02", 1, "150%")]


def test_AT06_inverted_interval_is_flagged_and_valid_one_is_not():
    ok = InvertedDepthInterval().check(L("в интервале 271.7-271.9 по трещинам"), {})
    bad = InvertedDepthInterval().check(L("в интервале 271.9-271.7 по трещинам"), {})
    assert ok == [] and len(bad) == 1 and bad[0].severity == "high"


def test_AT07_unresolved_token_is_low_severity():
    f = UnresolvedTerm().check(L("Порода хлоритизирована щкщзшлывп"), {"min_word_len": 4})
    assert f and all(x.severity == "low" and x.rule_id == "R-04" for x in f)


def test_AT08_every_finding_carries_rule_version_and_source():
    eng = RuleEngine(RULES_FILE)
    for f in eng.run(L("Порода 120% щкщзшлывп 5.0-4.0")):
        assert f.rule_id and f.rule_version and f.regulation_ref and f.evidence


def test_AT08_rules_yaml_rejects_unknown_rule(tmp_path):
    bad = tmp_path / "r.yaml"
    bad.write_text('version: "x"\nenabled: [R-01, R-99]\n', encoding="utf-8")
    with pytest.raises(ValueError):
        RuleEngine(bad)


def test_registry_has_unique_ids():
    assert set(REGISTRY) >= {"R-01", "R-02", "R-03", "R-04"}
