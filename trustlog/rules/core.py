"""First rules of the rule module (thin slice). Regulation references stay 'pending' until the
regulatory documents are chosen with the supervisor (backlog item PB-09, task T-13)."""
import re
import sys

from ..config import REPO_ROOT
from .base import Finding, RuleLine, register

sys.path.insert(0, str(REPO_ROOT / "src"))
from geo_dictionary import ROCK_TYPES, _WORD_RE, _lemma, correct_text  # noqa: E402  (prior work)

PENDING = "pending: regulatory source to be fixed in PB-09 (T-13)"
_ROCK_LEMMAS = {_lemma(t)[0] for t in ROCK_TYPES}
PCT_RE = re.compile(r"(\d{1,4})\s*%")
INTERVAL_RE = re.compile(r"(\d{1,4}[.,]\d{1,2})\s*[-–—]\s*(\d{1,4}[.,]\d{1,2})")


def _f(x: str) -> float:
    return float(x.replace(",", "."))


@register
class MissingRockType:
    """R-01: a page of a geological log should name the rock type of the interval."""
    id, version, severity, regulation_ref = "R-01", "2", "medium", PENDING

    def check(self, lines: list[RuleLine], params: dict) -> list[Finding]:
        text = " ".join(ln.text for ln in lines)
        extra = tuple(t.lower() for t in params.get("extra_rock_types", []))  # D-03: stems, e.g. "долерит"
        for w in _WORD_RE.findall(text):
            if _lemma(w)[0] in _ROCK_LEMMAS or (extra and w.lower().startswith(extra)):
                return []
        return [Finding(self.id, self.version, self.severity, "No rock-type term found on this page.",
                        text[:120] or "(no confident text)", self.regulation_ref, None)]


@register
class PercentOutOfRange:
    """R-02: a content share written as a percentage must lie in 0..100."""
    id, version, severity, regulation_ref = "R-02", "1", "high", PENDING

    def check(self, lines, params):
        hi = params.get("max_percent", 100)
        out = []
        for ln in lines:
            for m in PCT_RE.finditer(ln.text):
                if int(m.group(1)) > hi:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Percentage {m.group(1)}% is above {hi}%.", m.group(0),
                                       self.regulation_ref, ln.line_no))
        return out


@register
class InvertedDepthInterval:
    """R-03: a depth interval 'a-b' inside the description must have a < b."""
    id, version, severity, regulation_ref = "R-03", "1", "high", PENDING

    def check(self, lines, params):
        out = []
        for ln in lines:
            for m in INTERVAL_RE.finditer(ln.text):
                a, b = _f(m.group(1)), _f(m.group(2))
                if a >= b:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Depth interval {a}-{b} is empty or inverted.", m.group(0),
                                       self.regulation_ref, ln.line_no))
        return out


@register
class UnresolvedTerm:
    """R-04: a word that is neither a known Russian word nor close to a geological term."""
    id, version, severity, regulation_ref = "R-04", "2", "low", "terminology: src/geo_dictionary.py"

    def check(self, lines, params):
        min_len = params.get("min_word_len", 4)
        stems = tuple(t.lower() for t in params.get("extra_stems", []))

        def unresolved(text):
            return [c for c in correct_text(text, min_word_len=min_len).corrections if not c.applied]

        def ok(word):
            return (stems and word.lower().startswith(stems)) or not unresolved(word)

        # D-04: a word split over a hyphenless line break is checked as one word
        joined_ok = set()  # (line_no, word) halves that form a resolved word with their neighbour
        for a, b in zip(lines, lines[1:], strict=False):
            wa, wb = _WORD_RE.findall(a.text), _WORD_RE.findall(b.text)
            if wa and wb and not a.text.rstrip().endswith((".", ",", ";", ":", ")")) and wb[0][0].islower():
                if ok(wa[-1] + wb[0]):
                    joined_ok |= {(a.line_no, wa[-1]), (b.line_no, wb[0])}
        out = []
        for ln in lines:
            for c in unresolved(ln.text):
                if (ln.line_no, c.original) in joined_ok or (stems and c.original.lower().startswith(stems)):
                    continue
                out.append(Finding(self.id, self.version, self.severity,
                                   f"Unclear word '{c.original}' (closest term '{c.corrected}').",
                                   c.original, self.regulation_ref, ln.line_no))
        return out


# ---- R-05..R-10 (PB-09): data-quality rules of geological core description. Clause references are linked
# when the regulatory documents are fixed with the supervisor (PB-10); until then regulation_ref is PENDING.

SIZE_RANGE_RE = re.compile(r"от\s*(\d+(?:[.,]\d+)?)\s*(мм|см)?\s*до\s*(\d+(?:[.,]\d+)?)"
                           r"(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?\s*(мм|см)", re.I)
PCT_RANGE_RE = re.compile(r"(\d{1,3})\s*[-–]\s*(\d{1,3})\s*%")
SIZE_NO_UNIT_RE = re.compile(r"размер\w*\s+(?:от\s+|до\s+)?(\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?)"
                             r"(?!\s*(?:мм|см|м\b|[-–]|\d|до\b))", re.I)  # D-02: 'от 3-5 до 15-20мм'
ANGLE_RE = re.compile(r"(\d{1,3})\s*(?:[-–]\s*(\d{1,3}))?\s*°")
_MM = {"мм": 1.0, "см": 10.0}


@register
class InvertedSizeRange:
    """R-05: 'от A до B' (sizes) must have A <= B in mm; the first unit defaults to the second."""
    id, version, severity, regulation_ref = "R-05", "1", "medium", PENDING

    def check(self, lines, params):
        out = []
        for ln in lines:
            for m in SIZE_RANGE_RE.finditer(ln.text):
                u2 = m.group(4).lower()
                u1 = (m.group(2) or u2).lower()
                a, b = _f(m.group(1)) * _MM[u1], _f(m.group(3)) * _MM[u2]
                if a > b:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Size range starts above its end ({a:g} mm > {b:g} mm).", m.group(0),
                                       self.regulation_ref, ln.line_no))
        return out


@register
class InvertedPercentRange:
    """R-06: a percentage range 'a-b%' must have a <= b <= 100."""
    id, version, severity, regulation_ref = "R-06", "1", "medium", PENDING

    def check(self, lines, params):
        out = []
        for ln in lines:
            for m in PCT_RANGE_RE.finditer(ln.text):
                a, b = int(m.group(1)), int(m.group(2))
                if a > b or b > 100:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Percentage range {a}-{b}% is inverted or above 100%.", m.group(0),
                                       self.regulation_ref, ln.line_no))
        return out


@register
class SizeWithoutUnit:
    """R-07: a size ('размером до 10') must carry a unit (мм, см, м)."""
    id, version, severity, regulation_ref = "R-07", "2", "low", PENDING

    def check(self, lines, params):
        out = []
        for ln in lines:
            for m in SIZE_NO_UNIT_RE.finditer(ln.text):
                rest = ln.text[m.end():]
                if ln is lines[-1] or rest.strip():  # a number at a line end may continue on the next line
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Size '{m.group(1)}' has no unit.", m.group(0), self.regulation_ref,
                                       ln.line_no))
        return out


@register
class RepeatedLine:
    """R-08: the same non-trivial text on two consecutive lines (copy or scanning error)."""
    id, version, severity, regulation_ref = "R-08", "1", "low", "data quality"

    def check(self, lines, params):
        out = []
        min_len = params.get("min_len", 10)
        for prev, cur in zip(lines, lines[1:], strict=False):
            if len(cur.text.strip()) >= min_len and cur.text.strip().lower() == prev.text.strip().lower():
                out.append(Finding(self.id, self.version, self.severity, "Line repeats the previous line.",
                                   cur.text[:80], self.regulation_ref, cur.line_no))
        return out


@register
class UnreadablePage:
    """R-09: a page with fewer than min_lines lines of confident text cannot be checked automatically."""
    id, version, severity, regulation_ref = "R-09", "1", "high", "BR-03 confidence gating"

    def check(self, lines, params):
        n = sum(1 for ln in lines if len(ln.text.strip()) >= 3)
        if n < params.get("min_lines", 2):
            return [Finding(self.id, self.version, self.severity,
                            f"Only {n} line(s) of confident text on this page; enter or check the page by hand.",
                            f"{n} confident lines", self.regulation_ref, None)]
        return []


@register
class AngleOutOfRange:
    """R-10: an angle to the core axis must lie in 0..90 degrees (and a range must not be inverted)."""
    id, version, severity, regulation_ref = "R-10", "1", "high", PENDING

    def check(self, lines, params):
        out = []
        for ln in lines:
            for m in ANGLE_RE.finditer(ln.text):
                a = int(m.group(1))
                b = int(m.group(2)) if m.group(2) else a
                if not (0 <= a <= 90 and 0 <= b <= 90 and a <= b):
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Angle {m.group(0)} is outside 0-90° or inverted.", m.group(0),
                                       self.regulation_ref, ln.line_no))
        return out
