from pathlib import Path

import yaml

from . import core  # noqa: F401  registers the rules
from .base import REGISTRY, Finding, RuleLine


class RuleEngine:
    def __init__(self, rules_file: Path):
        cfg = yaml.safe_load(Path(rules_file).read_text(encoding="utf-8"))
        self.version = str(cfg["version"])
        self.params = cfg.get("params", {})
        unknown = [r for r in cfg["enabled"] if r not in REGISTRY]
        if unknown:
            raise ValueError(f"rules.yaml enables unknown rules: {unknown}")
        self.rules = [REGISTRY[r]() for r in cfg["enabled"]]

    def run(self, lines: list[RuleLine]) -> list[Finding]:
        findings = []
        for rule in self.rules:
            findings.extend(rule.check(lines, self.params.get(rule.id, {})))
        return findings


__all__ = ["RuleEngine", "RuleLine", "Finding", "REGISTRY"]
