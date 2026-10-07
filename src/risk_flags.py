# -*- coding: utf-8 -*-
"""
GeoHTR-RF: Structured field extraction + confidence-based risk flagging.

Takes recognized (and post-corrected) borehole-log text plus its per-fragment
HTR confidence/error signal, extracts structured fields (depth interval,
rock type, alteration, mineral content %), and raises deterministic,
auditable risk flags when something looks wrong — consistent with the
"decision traceability" theme of the SIDe'26 paper: every flag states
exactly which rule fired and on what evidence, nothing is a black-box score.

Flags implemented (all rule-based, no ML):
  - MISSING_DEPTH_INTERVAL   no depth interval recognized in the fragment
  - OVERLAPPING_INTERVAL     this fragment's depth interval overlaps the
                              previous fragment's (when fragments are
                              processed in depth order)
  - DEPTH_GAP                a gap between this fragment's interval and the
                              previous one (possible missing page/fragment)
  - MISSING_ROCK_TYPE        no recognized rock-type term found
  - LOW_HTR_CONFIDENCE       fragment-level CER (if supplied) exceeds a
                              configurable threshold -> route to human review
  - UNRESOLVED_TOKEN         post-correction left a token unmatched to the
                              vocabulary with no confident substitution
                              (see geo_dictionary.Correction(applied=False))
"""
import re
from dataclasses import dataclass, field as dc_field
from typing import Optional

from geo_dictionary import (
    ROCK_TYPES, ALTERATION, MINERALS, correct_text, _WORD_RE, _lemma,
)

DEPTH_RE = re.compile(
    r"(?P<d1>\d{1,4}(?:[.,]\d+)?)\s*[-–—]\s*(?P<d2>\d{1,4}(?:[.,]\d+)?)\s*м\b"
)
PCT_RE = re.compile(r"(?P<pct>\d{1,3})\s*%")


@dataclass
class ExtractedFields:
    fragment_id: str
    depth_from: Optional[float] = None
    depth_to: Optional[float] = None
    rock_types: list = dc_field(default_factory=list)
    alterations: list = dc_field(default_factory=list)
    minerals: list = dc_field(default_factory=list)
    mineral_pct: Optional[float] = None
    raw_text: str = ""


@dataclass
class RiskFlag:
    fragment_id: str
    code: str
    severity: str  # "high" | "medium" | "low"
    message: str
    evidence: str


def _lemma_set_contains(text: str, vocab_list) -> list:
    """Return which vocab terms (by lemma match) are present in text."""
    vocab_lemmas = {}
    for term in vocab_list:
        lemma, _, _ = _lemma(term)
        vocab_lemmas[lemma] = term
    found = []
    for w in _WORD_RE.findall(text):
        lemma, _, _ = _lemma(w)
        if lemma in vocab_lemmas and vocab_lemmas[lemma] not in found:
            found.append(vocab_lemmas[lemma])
    return found


def extract_fields(fragment_id: str, text: str) -> ExtractedFields:
    ef = ExtractedFields(fragment_id=fragment_id, raw_text=text)

    m = DEPTH_RE.search(text)
    if m:
        ef.depth_from = float(m.group("d1").replace(",", "."))
        ef.depth_to = float(m.group("d2").replace(",", "."))

    ef.rock_types = _lemma_set_contains(text, ROCK_TYPES)
    ef.alterations = _lemma_set_contains(text, ALTERATION)
    ef.minerals = _lemma_set_contains(text, MINERALS)

    pct_matches = PCT_RE.findall(text)
    if pct_matches:
        ef.mineral_pct = float(pct_matches[-1])

    return ef


def flag_fragment(ef: ExtractedFields, fragment_cer: Optional[float] = None,
                   cer_threshold: float = 0.30,
                   unresolved_corrections: Optional[list] = None) -> list:
    """Rule-based flags for a single fragment (no cross-fragment checks)."""
    flags = []

    if ef.depth_from is None:
        flags.append(RiskFlag(
            fragment_id=ef.fragment_id, code="MISSING_DEPTH_INTERVAL",
            severity="high",
            message="No depth interval recognized in this fragment.",
            evidence=ef.raw_text[:80],
        ))

    if not ef.rock_types:
        flags.append(RiskFlag(
            fragment_id=ef.fragment_id, code="MISSING_ROCK_TYPE",
            severity="medium",
            message="No recognized rock-type term in this fragment.",
            evidence=ef.raw_text[:80],
        ))

    if fragment_cer is not None and fragment_cer > cer_threshold:
        flags.append(RiskFlag(
            fragment_id=ef.fragment_id, code="LOW_HTR_CONFIDENCE",
            severity="high",
            message=f"Fragment CER {fragment_cer:.2f} exceeds threshold "
                     f"{cer_threshold:.2f} -> route to human review.",
            evidence=f"CER={fragment_cer:.3f}",
        ))

    if unresolved_corrections:
        for c in unresolved_corrections:
            if not c.applied:
                flags.append(RiskFlag(
                    fragment_id=ef.fragment_id, code="UNRESOLVED_TOKEN",
                    severity="low",
                    message=f"Token '{c.original}' did not confidently match "
                             f"the geological vocabulary (closest: "
                             f"'{c.corrected}', dist={c.distance}).",
                    evidence=c.original,
                ))

    return flags


def flag_sequence(fields_in_depth_order: list) -> list:
    """Cross-fragment checks: overlaps and gaps between consecutive
    fragments, assuming the list is already sorted by depth_from."""
    flags = []
    prev = None
    for ef in fields_in_depth_order:
        if prev is not None and prev.depth_to is not None and ef.depth_from is not None:
            if ef.depth_from < prev.depth_to:
                flags.append(RiskFlag(
                    fragment_id=ef.fragment_id, code="OVERLAPPING_INTERVAL",
                    severity="high",
                    message=f"Interval {ef.depth_from}-{ef.depth_to} overlaps "
                             f"previous fragment's {prev.depth_from}-{prev.depth_to}.",
                    evidence=f"{prev.fragment_id} -> {ef.fragment_id}",
                ))
            elif ef.depth_from - prev.depth_to > 0.5:
                flags.append(RiskFlag(
                    fragment_id=ef.fragment_id, code="DEPTH_GAP",
                    severity="medium",
                    message=f"Gap of {ef.depth_from - prev.depth_to:.1f} m between "
                             f"previous fragment's end ({prev.depth_to}) and this "
                             f"fragment's start ({ef.depth_from}) — possible missing data.",
                    evidence=f"{prev.fragment_id} -> {ef.fragment_id}",
                ))
        if ef.depth_from is not None:
            prev = ef
    return flags


if __name__ == "__main__":
    import json, pathlib
    base = pathlib.Path(__file__).parent.parent
    gt = json.loads((base / "dataset" / "ground_truth.json").read_text(encoding="utf-8"))

    print(f"{'fragment':10s} {'depth':>12s}  rocks / alterations / minerals")
    all_fields = []
    all_flags = []
    for k in sorted(gt.keys()):
        text = gt[k]
        corr = correct_text(text)
        ef = extract_fields(k, corr.text)
        all_fields.append(ef)
        depth_str = f"{ef.depth_from}-{ef.depth_to}" if ef.depth_from is not None else "—"
        print(f"{k:10s} {depth_str:>12s}  {ef.rock_types} / {ef.alterations[:2]} / {ef.minerals[:2]}")
        all_flags.extend(flag_fragment(ef, unresolved_corrections=corr.corrections))

    fields_sorted = sorted((f for f in all_fields if f.depth_from is not None),
                            key=lambda f: f.depth_from)
    all_flags.extend(flag_sequence(fields_sorted))

    print(f"\nTotal risk flags raised: {len(all_flags)}")
    by_code = {}
    for fl in all_flags:
        by_code.setdefault(fl.code, []).append(fl)
    for code, items in sorted(by_code.items()):
        print(f"  {code}: {len(items)}")

    out = base / "risk_flags_demo.json"
    out.write_text(json.dumps(
        [vars(f) for f in all_flags], ensure_ascii=False, indent=2
    ), encoding="utf-8")
    print(f"\nFull flag list written to {out}")
