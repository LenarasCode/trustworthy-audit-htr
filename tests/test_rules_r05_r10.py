"""AT-24 (PB-09): rules R-05..R-10, normal, boundary and negative cases."""
from trustlog.rules import RuleLine
from trustlog.rules.core import (AngleOutOfRange, InvertedPercentRange, InvertedSizeRange, RepeatedLine,
                                 SizeWithoutUnit, UnreadablePage)


def L(*texts):
    return [RuleLine(i, t, 0.9) for i, t in enumerate(texts)]


def ids(findings):
    return [(f.rule_id, f.line_no) for f in findings]


def test_R05_size_ranges():
    r = InvertedSizeRange()
    assert r.check(L("размером от 3-5мм до 15-20мм"), {}) == []
    assert r.check(L("размером от 6мм до 3-4см"), {}) == []          # 6 mm < 30 mm: units converted
    assert ids(r.check(L("размером от 20мм до 5мм"), {})) == [("R-05", 0)]
    assert r.check(L("от 5 до 5мм"), {}) == []                         # boundary: equal is fine


def test_R06_percent_ranges():
    r = InvertedPercentRange()
    assert r.check(L("(до 10-15%) выполнена хлоритом"), {}) == []
    assert ids(r.check(L("включений 30-20%"), {})) == [("R-06", 0)]
    assert ids(r.check(L("включений 90-120%"), {})) == [("R-06", 0)]
    assert r.check(L("включений 100-100%"), {}) == []                  # boundary


def test_R07_size_without_unit():
    r = SizeWithoutUnit()
    assert r.check(L("размером до 10мм, угловатой формы"), {}) == []
    assert ids(r.check(L("обломки размером до 10 угловатой формы"), {})) == [("R-07", 0)]
    # number at the end of a line that continues on the next line is not flagged
    assert r.check(L("включения размером до 3-4", "мм гидроокислов"), {}) == []


def test_R08_repeated_line():
    r = RepeatedLine()
    assert ids(r.check(L("Порода хлоритизирована", "порода хлоритизирована"), {"min_len": 10})) == [("R-08", 1)]
    assert r.check(L("до 5мм", "до 5мм"), {"min_len": 10}) == []       # short lines are ignored


def test_R09_unreadable_page():
    r = UnreadablePage()
    assert ids(r.check(L("Андезибазальты серые"), {"min_lines": 2})) == [("R-09", None)]
    assert ids(r.check([], {"min_lines": 2})) == [("R-09", None)]
    assert r.check(L("Андезибазальты серые", "Порода трещиновата"), {"min_lines": 2}) == []


def test_R10_angles():
    r = AngleOutOfRange()
    assert r.check(L("ориентированные под углами преимущественно 70-80°"), {}) == []
    assert r.check(L("под углом 90°"), {}) == []                       # boundary
    assert ids(r.check(L("под углами 80-70°"), {})) == [("R-10", 0)]
    assert ids(r.check(L("под углом 120°"), {})) == [("R-10", 0)]
