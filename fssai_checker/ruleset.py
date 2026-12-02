"""Load the structured rule file. Citations live there, not in prose scattered through the app."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

PACKAGE = Path(__file__).resolve().parent
RULES_PATH = PACKAGE / "data" / "rules.yaml"
ROOT = PACKAGE.parent


@dataclass(frozen=True)
class Rule:
    id: str
    title: str
    category: str
    citation: str
    instrument: str
    citation_status: str
    mandatory: bool
    affects_overall: bool
    requirement: str


@dataclass(frozen=True)
class Ruleset:
    version: str
    meta: dict
    rules: tuple[Rule, ...]

    def by_id(self) -> dict[str, Rule]:
        return {rule.id: rule for rule in self.rules}


@lru_cache(maxsize=1)
def load_ruleset() -> Ruleset:
    raw = yaml.safe_load(RULES_PATH.read_text(encoding="utf-8"))
    rules = tuple(
        Rule(
            id=item["id"],
            title=item["title"],
            category=item["category"],
            citation=item["citation"],
            instrument=item["instrument"],
            citation_status=item["citation_status"],
            mandatory=bool(item["mandatory"]),
            affects_overall=bool(item["affects_overall"]),
            requirement=" ".join(item["requirement"].split()),
        )
        for item in raw["rules"]
    )
    return Ruleset(version=str(raw["meta"]["version"]), meta=raw["meta"], rules=rules)


def ruleset_sha256() -> str:
    import hashlib

    digest = hashlib.sha256(RULES_PATH.read_bytes()).hexdigest()
    return digest[:12]
