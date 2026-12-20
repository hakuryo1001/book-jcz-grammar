"""Tokens shared by the segmenter, the tagger, and the converter."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Morph:
    text: str
    category: str = "content"
    rule_id: str | None = None
    jyutping: str | None = None
    convert: bool = False


@dataclass(frozen=True)
class Chunk:
    """One spaced word. Morphemes inside it are written with no space."""

    morphs: tuple[Morph, ...]
    locked: bool = False

    @property
    def text(self) -> str:
        return "".join(morph.text for morph in self.morphs)

    @staticmethod
    def of(text: str, *, locked: bool = False) -> Chunk:
        return Chunk((Morph(text),), locked=locked)


@dataclass(frozen=True)
class Token:
    text: str
    jyutping: str | None
    category: str
    rule_id: str | None
    convert: bool
    bound: bool = False


def join(left: Chunk, right: Chunk) -> Chunk:
    return Chunk(left.morphs + right.morphs, locked=False)


def tagged(text: str, category: str, rule_id: str) -> Chunk:
    return Chunk((Morph(text, category, rule_id),))
