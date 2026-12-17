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


# ---- regression tests for defects found by the rule run on reference text (Assignment 4)

def test_D02_size_range_with_unit_after_second_number_is_not_flagged():
    from trustlog.rules.core import SizeWithoutUnit
    assert SizeWithoutUnit().check(L("10-15% размером от 3-5 до 15-20мм,"), {}) == []
    assert ids(SizeWithoutUnit().check(L("обломки размером до 10 угловатой формы"), {})) == [("R-07", 0)]


def test_D03_extra_rock_types_are_recognised():
    from trustlog.rules.core import MissingRockType
    params = {"extra_rock_types": ["долерит", "трахибазальт", "метасоматит"]}
    assert MissingRockType().check(L("Долериты буровато-серые с мелко"), params) == []
    assert MissingRockType().check(L("Трахибазальты красно-бурые"), params) == []
    assert ids(MissingRockType().check(L("Порода хлоритизирована"), params)) == [("R-01", None)]


def test_D04_word_split_over_line_break_is_not_flagged():
    from trustlog.rules.core import UnresolvedTerm
    lines = L("Андезибазальты средне-мелковкрап", "ленные, порфировые. Порода")
    params = {"min_word_len": 4, "extra_stems": ["мелковкраплен", "средне-мелковкраплен"]}
    assert UnresolvedTerm().check(lines, params) == []
    # a real garbage token is still flagged
    assert ids(UnresolvedTerm().check(L("Порода щкщзшлывп хлоритом"), params)) == [("R-04", 0)]
