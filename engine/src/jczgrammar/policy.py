"""Which categories are written in Jyutcitzi. Content words never are."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

POLICY_PATH = Path(__file__).resolve().parent / "data" / "policy.yaml"


@dataclass(frozen=True)
class Policy:
    convert: frozenset[str]

    def allows(self, category: str) -> bool:
        return category in self.convert


@lru_cache(maxsize=1)
def default_policy() -> Policy:
    data = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
    return Policy(frozenset(data["convert"]))


def policy_from_names(names: list[str]) -> Policy:
    return Policy(frozenset(names))
