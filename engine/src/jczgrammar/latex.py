"""Mask LaTeX that is not Cantonese prose, then restore it."""

from __future__ import annotations

import re

from .ortho import BROAD, HAN, PLACEHOLDER

SKIP_COMMANDS = {
    "index",
    "label",
    "ref",
    "eqref",
    "pageref",
    "cite",
    "citep",
    "citet",
    "url",
    "hyperref",
}


def escaped(text: str, i: int) -> bool:
    slashes = 0
    k = i - 1
    while k >= 0 and text[k] == "\\":
        slashes += 1
        k -= 1
    return slashes % 2 == 1


def match_delim(text: str, i: int, open_c: str, close_c: str) -> int:
    depth = 0
    j = i
    n = len(text)
    while j < n:
        if text[j] == "\\" and j + 1 < n:
            j += 2
            continue
        if text[j] == open_c:
            depth += 1
        elif text[j] == close_c:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def skip_command_args(text: str, j: int) -> int:
    n = len(text)
    while j < n and text[j] in " \t\n*":
        j += 1
    if j < n and text[j] == "[":
        j = match_delim(text, j, "[", "]")
    while j < n and text[j] == "{":
        j = match_delim(text, j, "{", "}")
    return j


def mask(text: str) -> tuple[str, list[str]]:
    """Replace comments, math, and non-prose commands with placeholders."""
    slots: list[str] = []
    out: list[str] = []
    i = 0
    n = len(text)

    def park(chunk: str) -> None:
        slots.append(chunk)
        out.append(f"\uE000{len(slots) - 1}\uE001")

    while i < n:
        if text[i] == "%" and not escaped(text, i):
            j = text.find("\n", i)
            j = n if j < 0 else j + 1
            park(text[i:j])
            i = j
            continue
        if text[i] == "$" and not escaped(text, i):
            if i + 1 < n and text[i + 1] == "$":
                j = text.find("$$", i + 2)
                j = n if j < 0 else j + 2
            else:
                j = i + 1
                while j < n:
                    if text[j] == "$" and not escaped(text, j):
                        j += 1
                        break
                    if text[j] == "\\" and j + 1 < n:
                        j += 2
                        continue
                    j += 1
            park(text[i:j])
            i = j
            continue
        if text.startswith("\\[", i) or text.startswith("\\(", i):
            close = "\\]" if text[i + 1] == "[" else "\\)"
            j = text.find(close, i + 2)
            j = n if j < 0 else j + 2
            park(text[i:j])
            i = j
            continue
        if text[i] == "\\":
            matched = re.match(r"\\[a-zA-Z@]+", text[i:])
            if matched and matched.group(0)[1:] in SKIP_COMMANDS:
                j = skip_command_args(text, i + len(matched.group(0)))
                park(text[i:j])
                i = j
                continue
            step = len(matched.group(0)) if matched else 2
            out.append(text[i : i + step])
            i += step
            continue
        out.append(text[i])
        i += 1
    return "".join(out), slots


def unmask(text: str, slots: list[str]) -> str:
    def repl(matched: re.Match[str]) -> str:
        return slots[int(matched.group(1))]

    return PLACEHOLDER.sub(repl, text)


def brace_spaces(text: str, *, broad: bool = False) -> str:
    """Keep a space when a Cantonese word sits against ``\\emph{...}``."""
    chars = BROAD if broad else HAN
    text = re.sub(rf"(?<=[{chars}])(\}}+)(?=[{chars}])", r"\1 ", text)
    # \jcz{...} is a particle we just wrapped. It is not a command sitting
    # between two Cantonese words, so it does not take a leading space.
    text = re.sub(rf"(?<=[{chars}])(\\(?!jcz\b)[a-zA-Z@]+)(?=\{{)", r" \1", text)
    return re.sub(r"  +", " ", text)
