"""AT-04 (FR-04 gating) and AT-10 (FR-09 audit chain)."""
from pathlib import Path

from sqlalchemy import text

from trustlog import audit
from trustlog.db import make_session_factory
from trustlog.rules import RuleEngine, RuleLine
from trustlog.trust import gate_and_check

RULES_FILE = Path(__file__).resolve().parent.parent / "trustlog" / "rules" / "rules.yaml"


def test_AT04_every_line_below_tau_is_escalated_and_none_above():
    lines = [RuleLine(0, "Андезибазальты серые", 0.95), RuleLine(1, "щкщзшл", 0.30),
             RuleLine(2, "", 0.05), RuleLine(3, "Порода трещиновата", 0.50)]
    gated, escalated = gate_and_check(lines, RuleEngine(RULES_FILE), tau=0.5)
    assert escalated == [1, 2]
    trust_items = [g for g in gated if g.finding.rule_id == "TRUST-01"]
    assert sorted(g.finding.line_no for g in trust_items) == [1, 2]
    # findings on uncertain lines are marked so; none of them is presented as confident
    assert all(g.gating == "uncertain" for g in gated if g.finding.line_no in (1, 2))


def test_AT04_page_rule_judged_on_confident_text_only():
    # rock type is only on an uncertain line -> R-01 must fire on the confident text
    lines = [RuleLine(0, "Порода трещиновата", 0.9), RuleLine(1, "Андезибазальты", 0.2)]
    gated, _ = gate_and_check(lines, RuleEngine(RULES_FILE), tau=0.5)
    assert any(g.finding.rule_id == "R-01" and g.gating == "confident" for g in gated)


def test_AT10_audit_chain_detects_tampering(db_url):
    sf = make_session_factory(db_url)
    with sf() as s, s.begin():
        for i in range(5):
            audit.append(s, "reviewer1", "flag.decided", {"flag_id": i, "verdict": "accepted"})
    with sf() as s:
        assert audit.verify_chain(s) == (True, None)
    with sf() as s, s.begin():  # simulate an edit by someone with database rights
        cast = "CAST(:p AS JSON)" if s.bind.dialect.name == "postgresql" else ":p"
        # the f-string only picks one of two constant SQL fragments; the value is a bound parameter
        sql = text(f"UPDATE audit_log SET payload = {cast} WHERE id = 3")  # noqa: S608
        s.execute(sql, {"p": '{"flag_id": 2, "verdict": "rejected"}'})
    with sf() as s:
        assert audit.verify_chain(s) == (False, 3)


def test_AT10_deleting_a_record_is_detected(db_url):
    sf = make_session_factory(db_url)
    with sf() as s, s.begin():
        for i in range(4):
            audit.append(s, "a", "x", {"i": i})
    with sf() as s, s.begin():
        s.execute(text("DELETE FROM audit_log WHERE id = 2"))
    with sf() as s:
        assert audit.verify_chain(s) == (False, 3)
