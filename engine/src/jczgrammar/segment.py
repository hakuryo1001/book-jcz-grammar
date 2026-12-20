"""Segment Cantonese and space words the way the chapters are spaced."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pycantonese

from .fuse import fuse_verbs, peel_particle, rejoin_ge
from .latex import brace_spaces, mask, unmask
from .models import Chunk
from .ortho import BETWEEN, NO_SPACE_AFTER, NO_SPACE_BEFORE, RUN

CHAPTER_NAMES = (
    ["preface.tex"]
    + [f"{n}.tex" for n in range(1, 11)]
    + ["answers.tex"]
)


def book_root() -> Path | None:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "translation" / "glossary.tsv").is_file() and (
            parent / "chapters-cantonese"
        ).is_dir():
            return parent
    return None


def resolve_glossary(path: Path | None = None) -> Path | None:
    if path is not None:
        return path
    root = book_root()
    if root is None:
        return None
    glossary = root / "translation" / "glossary.tsv"
    return glossary if glossary.is_file() else None


@lru_cache(maxsize=4)
def _load_terms_cached(path: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    terms: list[str] = []
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines()):
        if i == 0 or not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        term = parts[1].strip()
        if len(term) >= 2 and all("\u3400" <= ch <= "\u9fff" for ch in term):
            terms.append(term)
    terms = sorted(set(terms), key=len, reverse=True)
    by_first: dict[str, list[str]] = {}
    for term in terms:
        by_first.setdefault(term[0], []).append(term)
    return tuple((key, tuple(value)) for key, value in by_first.items())


def load_terms(path: Path | None = None) -> dict[str, tuple[str, ...]]:
    resolved = resolve_glossary(path)
    if resolved is None:
        return {}
    return dict(_load_terms_cached(str(resolved)))


def segment_run(run: str, by_first: dict[str, tuple[str, ...]]) -> list[Chunk]:
    raw: list[tuple[str, bool]] = []
    i = 0
    n = len(run)
    while i < n:
        hit = None
        for term in by_first.get(run[i], ()):
            if run.startswith(term, i):
                hit = term
                break
        if hit:
            raw.append((hit, True))
            i += len(hit)
            continue
        j = i + 1
        while j < n:
            if any(run.startswith(term, j) for term in by_first.get(run[j], ())):
                break
            j += 1
        for word in pycantonese.segment(run[i:j]):
            for piece in peel_particle(word):
                raw.append((piece, False))
        i = j
    chunks = [Chunk.of(text, locked=locked) for text, locked in raw]
    return rejoin_ge(fuse_verbs(chunks))


def join_parts(parts: list[str]) -> str:
    out: list[str] = []
    for word in parts:
        if not word:
            continue
        if not out:
            out.append(word)
            continue
        prev = out[-1]
        glue = (
            prev[-1] in NO_SPACE_AFTER
            or word[0] in NO_SPACE_BEFORE
            or not ("\u3400" <= prev[-1] <= "\u9fff")
            or not ("\u3400" <= word[0] <= "\u9fff")
        )
        if not glue:
            out.append(" ")
        out.append(word)
    return "".join(out)


def space_text(text: str, by_first: dict[str, tuple[str, ...]] | None = None) -> str:
    """Insert spaces between Cantonese words. Idempotent on chapter prose."""
    if by_first is None:
        by_first = load_terms()
    masked, slots = mask(text)
    masked = BETWEEN.sub("", masked)

    def repl(matched):
        chunks = segment_run(matched.group(0), by_first)
        return join_parts([chunk.text for chunk in chunks])

    spaced = RUN.sub(repl, masked)
    return unmask(brace_spaces(spaced), slots)


def chapter_paths(root: Path | None = None) -> list[Path]:
    root = root or book_root()
    if root is None:
        return []
    chapters = root / "chapters-cantonese"
    return [chapters / name for name in CHAPTER_NAMES]


def space_paths(paths: list[Path], glossary: Path | None = None) -> None:
    by_first = load_terms(glossary)
    for path in paths:
        original = path.read_text(encoding="utf-8")
        spaced = space_text(original, by_first)
        path.write_text(spaced, encoding="utf-8")
        print(f"{path.name}: {len(original)} -> {len(spaced)}")
