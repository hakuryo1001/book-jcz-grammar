"""Hand-written word overrides. A matching form replaces naive conversion."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

RULESET_PATH = Path(__file__).resolve().parent / "data" / "ruleset.yaml"


@dataclass(frozen=True)
class Part:
    keep: str | None = None
    jyutping: str | None = None


@dataclass(frozen=True)
class Rule:
    form: str
    parts: tuple[Part, ...]


@lru_cache(maxsize=1)
def load_ruleset() -> tuple[Rule, ...]:
    data = yaml.safe_load(RULESET_PATH.read_text(encoding="utf-8")) or {}
    rules: list[Rule] = []
    for raw in data.get("entries") or []:
        parts: list[Part] = []
        for part in raw.get("parts") or []:
            keep = part.get("keep")
            reading = part.get("jyutping")
            if keep and reading:
                raise ValueError(f"{raw.get('form')}: a part cannot both keep and encode")
            if not keep and not reading:
                raise ValueError(f"{raw.get('form')}: a part needs keep or jyutping")
            parts.append(Part(keep=keep, jyutping=reading))
        form = raw["form"]
        if not form or not parts:
            raise ValueError(f"ruleset entry needs a form and parts: {raw!r}")
        rules.append(Rule(form=form, parts=tuple(parts)))
    return tuple(rules)


def lookup(text: str) -> Rule | None:
    """The longest ruleset form that equals this word."""
    found = [rule for rule in load_ruleset() if rule.form == text]
    if not found:
        return None
    return max(found, key=lambda rule: len(rule.form))
