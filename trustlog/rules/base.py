"""Rule plug-in interface (ADR-04 / AD-10 of Assignment 1).

A rule is a small class with id, version, severity and a check() over the lines of one page.
Rules never see line images, only text and confidence, and never call an ML model (BR-02).
"""
from dataclasses import dataclass
from typing import Protocol


@dataclass
class RuleLine:
    line_no: int
    text: str
    confidence: float


@dataclass
class Finding:
    rule_id: str
    rule_version: str
    severity: str          # high | medium | low
    message: str
    evidence: str          # quoted text that triggered the rule
    regulation_ref: str    # clause or source the rule is based on
    line_no: int | None    # None = page-level finding


class Rule(Protocol):
    id: str
    version: str
    severity: str
    regulation_ref: str

    def check(self, lines: list[RuleLine], params: dict) -> list[Finding]: ...


REGISTRY: dict[str, type] = {}


def register(cls):
    """Class decorator: adds a rule to the registry under its id."""
    if cls.id in REGISTRY:
        raise ValueError(f"duplicate rule id {cls.id}")
    REGISTRY[cls.id] = cls
    return cls
