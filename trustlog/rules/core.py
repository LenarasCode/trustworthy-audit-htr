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
    id, version, severity, regulation_ref = "R-01", "1", "medium", PENDING

    def check(self, lines: list[RuleLine], params: dict) -> list[Finding]:
        text = " ".join(l.text for l in lines)
        if any(_lemma(w)[0] in _ROCK_LEMMAS for w in _WORD_RE.findall(text)):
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
        for l in lines:
            for m in PCT_RE.finditer(l.text):
                if int(m.group(1)) > hi:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Percentage {m.group(1)}% is above {hi}%.", m.group(0),
                                       self.regulation_ref, l.line_no))
        return out


@register
class InvertedDepthInterval:
    """R-03: a depth interval 'a-b' inside the description must have a < b."""
    id, version, severity, regulation_ref = "R-03", "1", "high", PENDING

    def check(self, lines, params):
        out = []
        for l in lines:
            for m in INTERVAL_RE.finditer(l.text):
                a, b = _f(m.group(1)), _f(m.group(2))
                if a >= b:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Depth interval {a}-{b} is empty or inverted.", m.group(0),
                                       self.regulation_ref, l.line_no))
        return out


@register
class UnresolvedTerm:
    """R-04: a word that is neither a known Russian word nor close to a geological term."""
    id, version, severity, regulation_ref = "R-04", "1", "low", "terminology: src/geo_dictionary.py"

    def check(self, lines, params):
        out = []
        for l in lines:
            for c in correct_text(l.text, min_word_len=params.get("min_word_len", 4)).corrections:
                if not c.applied:
                    out.append(Finding(self.id, self.version, self.severity,
                                       f"Unclear word '{c.original}' (closest term '{c.corrected}').",
                                       c.original, self.regulation_ref, l.line_no))
        return out
