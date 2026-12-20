"""Write selected morphemes in Jyutcitzi. Content words stay in honzi."""

from __future__ import annotations

from .latex import brace_spaces, mask, unmask
from .models import Chunk
from .ortho import BETWEEN, NO_SPACE_AFTER, NO_SPACE_BEFORE, RUN
from .policy import Policy
from .ruleset import Rule, lookup
from .segment import load_terms, segment_run, space_text
from .tagger import analyze

MODES = ("johab", "johab_linear")


def encode_reading(reading: str, mode: str) -> str | None:
    """Encode one or more Jyutping syllables.

    ``johab`` is the composed block: private-use letters joined into one
    square (``jczspec.johab.to_johab``). ``johab_linear`` is those letters
    written in a row as ordinary characters.
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    from jczspec.johab import to_johab, to_johab_linear
    from jczspec.parse import parse_syllable

    encode = to_johab if mode == "johab" else to_johab_linear
    parts: list[str] = []
    for syllable in reading.split():
        parses = parse_syllable(syllable, dual=True)
        if not parses:
            return None
        parts.append(encode(parses[0]))
    return "".join(parts)


def _spell(reading: str, mode: str, latex_wrap: bool) -> str:
    encoded = encode_reading(reading, mode)
    if not encoded:
        return reading
    return "\\jcz{" + encoded + "}" if latex_wrap else encoded


def _rule_surface(rule: Rule, mode: str, latex_wrap: bool) -> str:
    parts: list[str] = []
    for part in rule.parts:
        if part.keep:
            parts.append(part.keep)
        elif part.jyutping:
            parts.append(_spell(part.jyutping, mode, latex_wrap))
    return "".join(parts)


def _surface(
    chunk: Chunk,
    mode: str | None,
    latex_wrap: bool,
    *,
    ruleset: bool = False,
    naive: bool = True,
) -> str:
    if ruleset and mode is not None:
        rule = lookup(chunk.text)
        if rule is not None:
            return _rule_surface(rule, mode, latex_wrap)
    if not naive or mode is None:
        return chunk.text
    parts: list[str] = []
    for morph in chunk.morphs:
        if morph.convert and morph.jyutping:
            encoded = encode_reading(morph.jyutping, mode)
            if encoded:
                parts.append("\\jcz{" + encoded + "}" if latex_wrap else encoded)
                continue
        parts.append(morph.text)
    return "".join(parts)


def _join(originals: list[str], surfaces: list[str]) -> str:
    """Space words by the honzi boundaries, then emit the converted surfaces."""
    out: list[str] = []
    prev = ""
    for orig, surface in zip(originals, surfaces):
        if not orig:
            continue
        if not out:
            out.append(surface)
            prev = orig
            continue
        glue = (
            prev[-1] in NO_SPACE_AFTER
            or orig[0] in NO_SPACE_BEFORE
            or not ("\u3400" <= prev[-1] <= "\u9fff")
            or not ("\u3400" <= orig[0] <= "\u9fff")
        )
        if not glue:
            out.append(" ")
        out.append(surface)
        prev = orig
    return "".join(out)


def render(
    chunks: list[Chunk],
    mode: str | None,
    *,
    latex_wrap: bool = False,
    ruleset: bool = False,
    naive: bool = True,
) -> str:
    originals = [chunk.text for chunk in chunks]
    surfaces = [
        _surface(chunk, mode, latex_wrap, ruleset=ruleset, naive=naive)
        for chunk in chunks
    ]
    return _join(originals, surfaces)


def convert(
    text: str,
    mode: str = "johab",
    *,
    segment_only: bool = False,
    policy: Policy | None = None,
    latex_wrap: bool = False,
    ruleset: bool = True,
) -> str:
    """Space Cantonese and, unless segment_only, convert the selected particles.

    The canonical ruleset is on by default. A matching word is rendered from
    that entry. Other words still follow the category policy, or stay in
    characters when ``segment_only`` is set. Pass ``ruleset=False`` to skip it.
    """
    if segment_only and not ruleset:
        return space_text(text)
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    by_first = load_terms()
    masked, slots = mask(text)
    masked = BETWEEN.sub("", masked)
    def repl(matched):
        chunks = analyze(segment_run(matched.group(0), by_first), policy)
        return render(
            chunks,
            mode,
            latex_wrap=latex_wrap,
            ruleset=ruleset,
            naive=not segment_only,
        )

    return unmask(brace_spaces(RUN.sub(repl, masked), broad=True), slots)
