"""Function-word lexicon. One YAML file per category."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parent / "data" / "lexicon"


@dataclass(frozen=True)
class Entry:
    hanzi: str
    jyutping: tuple[str, ...]
    category: str
    rule_ids: tuple[str, ...]
    gloss: str
    my: str

    @property
    def reading(self) -> str:
        return " ".join(self.jyutping)


@dataclass(frozen=True)
class Lexicon:
    entries: tuple[Entry, ...]

    def by_hanzi(self) -> dict[str, tuple[Entry, ...]]:
        found: dict[str, list[Entry]] = {}
        for entry in self.entries:
            found.setdefault(entry.hanzi, []).append(entry)
        return {key: tuple(value) for key, value in found.items()}

    def find(self, hanzi: str, rule_id: str | None) -> Entry | None:
        if not rule_id:
            return None
        for entry in self.by_hanzi().get(hanzi, ()):
            if rule_id in entry.rule_ids:
                return entry
        return None

    def find_category(self, hanzi: str, category: str) -> Entry | None:
        hits = [
            entry
            for entry in self.by_hanzi().get(hanzi, ())
            if entry.category == category
        ]
        if len(hits) == 1:
            return hits[0]
        return None

    def categories(self) -> list[str]:
        return sorted({entry.category for entry in self.entries})


def _reading(value: str | list[str]) -> tuple[str, ...]:
    if isinstance(value, str):
        return tuple(value.split())
    return tuple(value)


@lru_cache(maxsize=1)
def load_lexicon() -> Lexicon:
    entries: list[Entry] = []
    for path in sorted(DATA.glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        default_category = data.get("category", path.stem)
        default_my = str(data.get("my", ""))
        for raw in data.get("entries") or []:
            rules = raw.get("rule_ids") or [raw["rule_id"]]
            entries.append(
                Entry(
                    hanzi=raw["hanzi"],
                    jyutping=_reading(raw["jyutping"]),
                    category=raw.get("category", default_category),
                    rule_ids=tuple(rules),
                    gloss=raw.get("gloss", ""),
                    my=str(raw.get("my", default_my)),
                )
            )
    return Lexicon(tuple(entries))
