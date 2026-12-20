"""Join particles to their hosts.

The decisions match the spacer that wrote ``chapters-cantonese/``.
Rule ids are recorded on the particle so a later pass can convert it
without putting a space inside the word.
"""

from __future__ import annotations

import pycantonese

from .models import Chunk, join, tagged

# One-character words the segmenter sometimes glues to a neighbour.
# 唔係 and 就係 stay together: both characters are function words.
EDGE = set("係嘅噉嚟喺咗呢嗰啲畀冇")
FUNC = EDGE | set("唔佢就緊過啦喇咪")

DEGREE = set("好更幾太最")
ASPECT = ("埋晒", "咗", "緊", "住", "過", "埋", "晒")
PRONOUNS = {"我", "你", "佢", "我哋", "你哋", "佢哋", "人哋", "自己", "大家", "邊個"}
MODIFIER_TAGS = {"ADJ", "AUX"}
LOCALIZERS = {"入面", "出面", "上面", "下面", "前面", "後面", "裡面", "裏面", "中間"}
NEGATION = ("唔", "不")
_ISOLATED: dict[str, str] = {}


def peel_particle(word: str) -> list[str]:
    """Split a function word off the edge of a content word."""
    if len(word) < 2:
        return [word]
    if len(word) == 2 and word[0] in FUNC and word[1] in FUNC:
        return [word]
    parts: list[str] = []
    if word[0] in EDGE and word[1] not in FUNC:
        parts.append(word[0])
        word = word[1:]
    if len(word) >= 2 and word[-1] in EDGE and word[-2] not in FUNC:
        parts.append(word[:-1])
        parts.append(word[-1])
    else:
        parts.append(word)
    return parts


def _can_host(token: str) -> bool:
    """A verb can take 得, aspect, or 出嚟. A pronoun, particle, or mark cannot."""
    if not token or token in PRONOUNS or token in FUNC or token == "得":
        return False
    from .ortho import NO_SPACE_AFTER, NO_SPACE_BEFORE

    if token[0] in NO_SPACE_BEFORE or token[0] in NO_SPACE_AFTER:
        return False
    if token in ASPECT:
        return False
    return True


def _tags(words: list[str]) -> list[str]:
    if not words:
        return []
    return [tag for _, tag in pycantonese.pos_tag(words, tagset="universal")]


def _stripped_stem(word: str) -> str | None:
    stem = word
    stripped = False
    for neg in NEGATION:
        if stem.startswith(neg) and len(stem) > len(neg):
            stem = stem[len(neg):]
            stripped = True
            break
    if stem and stem[0] in DEGREE and len(stem) > 1:
        stem = stem[1:]
        stripped = True
    return stem if stripped else None


def _stem_tags(words: list[str]) -> dict[str, str]:
    stems = [stem for word in words if (stem := _stripped_stem(word))]
    found: dict[str, str] = {}
    if stems:
        for stem, tag in zip(stems, _tags(stems)):
            found[stem] = tag
    return found


def _isolated_tag(word: str) -> str:
    """The tag of a word on its own. Inside a sentence, 可能 is often a noun."""
    if word not in _ISOLATED:
        _ISOLATED[word] = pycantonese.pos_tag([word], tagset="universal")[0][1]
    return _ISOLATED[word]


def _is_property(word: str, tag: str, stem_tags: dict[str, str]) -> bool:
    if tag in MODIFIER_TAGS:
        return True
    stem = _stripped_stem(word)
    if stem and stem_tags.get(stem) in MODIFIER_TAGS:
        return True
    if tag == "NOUN" and _isolated_tag(word) in MODIFIER_TAGS:
        return True
    return False


def fuse_verbs(parts: list[Chunk]) -> list[Chunk]:
    """Fuse closed-class words, then aspect, then adverbial 嚟講."""
    if not parts:
        return parts
    tags = _tags([part.text for part in parts])
    fused = _fuse_gewaa(parts, tags)
    fused = _fuse_copula(fused)
    fused = _fuse_m(fused)
    fused = _fuse_marker(fused, {"得"})
    fused = _fuse_aspect(fused)
    fused = _fuse_ceotlei(fused)
    fused = _split_glued_lei(fused)
    fused = _fuse_leigoeng(fused)
    fused = _fuse_jatzen(fused)
    return fused


def _fuse_copula(parts: list[Chunk]) -> list[Chunk]:
    """但係、唔係、就係 are single words. Other uses of 係 stay separate."""
    out: list[Chunk] = []
    for word in parts:
        if word.text == "係" and out and out[-1].text in {"但", "唔", "就"}:
            prev = out[-1].text
            if prev == "唔":
                left = tagged("唔", "negator", "NEG-m")
            elif prev == "不":
                left = tagged("不", "negator", "NEG-bat")
            elif prev == "就":
                left = tagged("就", "adverb", "ADV-zau")
            else:
                left = tagged("但", "conjunction", "CONJ-daan")
            out[-1] = join(left, tagged("係", "copula", "COP-hai"))
        else:
            out.append(word)
    return out


def _fuse_m(parts: list[Chunk]) -> list[Chunk]:
    """唔/不 joins an adjective. Either one in front of a verb stays separate."""
    if not any(word.text in NEGATION for word in parts):
        return parts
    tags = _tags([part.text for part in parts])
    stem_tags = _stem_tags([part.text for part in parts])
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            parts[i].text in NEGATION
            and i + 1 < n
            and parts[i + 1].text != "係"
            and _is_property(parts[i + 1].text, tags[i + 1], stem_tags)
        ):
            rule = "NEG-m" if parts[i].text == "唔" else "NEG-bat"
            out.append(join(tagged(parts[i].text, "negator", rule), parts[i + 1]))
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _fuse_jatzen(parts: list[Chunk]) -> list[Chunk]:
    """一陣先 is one adverb. 一陣 就 and 玩 一陣 stay separate."""
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if i + 1 < n and parts[i].text == "一陣" and parts[i + 1].text == "先":
            out.append(Chunk.of("一陣先"))
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _split_glued_lei(parts: list[Chunk]) -> list[Chunk]:
    """PyCantonese sometimes glues 嚟 onto the host: 具體嚟 + 講.

    The chapters write 具體嚟講 as one word. Splitting 嚟 back off lets
    the adverbial rule fire. A pronoun host is left alone, which keeps
    佢 嚟 講 spaced the way the chapters already have it.
    """
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        word = parts[i]
        if (
            not word.locked
            and i + 1 < n
            and parts[i + 1].text == "講"
            and word.text.endswith("嚟")
            and len(word.text) > 1
            and _can_host(word.text[:-1])
        ):
            out.append(Chunk.of(word.text[:-1]))
            out.append(Chunk.of("嚟"))
            i += 1
            continue
        out.append(word)
        i += 1
    return out


def _fuse_leigoeng(parts: list[Chunk]) -> list[Chunk]:
    """嚟講 is an adverbial ending on the word before it."""
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i].text == "嚟"
            and parts[i + 1].text == "講"
            and out
            and _can_host(out[-1].text)
        ):
            out[-1] = join(out[-1], tagged("嚟講", "adverbial", "ADV-leigoeng"))
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _fuse_gewaa(parts: list[Chunk], tags: list[str]) -> list[Chunk]:
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i].text == "嘅"
            and parts[i + 1].text == "話"
            and not (i > 0 and _possessive_host(parts[i - 1].text, tags[i - 1]))
        ):
            out.append(
                join(
                    tagged("嘅", "structural", "GEWAA-cond"),
                    tagged("話", "complementizer", "GEWAA-cond"),
                )
            )
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _possessive_host(word: str, tag: str) -> bool:
    return word in PRONOUNS or tag == "NOUN"


def _fuse_marker(parts: list[Chunk], markers: set[str]) -> list[Chunk]:
    out: list[Chunk] = []
    for word in parts:
        if word.text in markers and out and _can_host(out[-1].text):
            out[-1] = join(out[-1], tagged(word.text, "structural", "DAK-pot"))
        else:
            out.append(word)
    return out


def _aspect_chunk(marker: str) -> Chunk:
    if marker == "埋晒":
        return join(
            tagged("埋", "aspect", "ASP-maai"),
            tagged("晒", "aspect", "ASP-saai"),
        )
    rule = {
        "咗": "ASP-zo",
        "緊": "ASP-gan",
        "住": "ASP-zyu",
        "過": "ASP-gwo",
        "埋": "ASP-maai",
        "晒": "ASP-saai",
    }[marker]
    return tagged(marker, "aspect", rule)


def _fuse_aspect(parts: list[Chunk]) -> list[Chunk]:
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        word = parts[i].text
        if (
            i + 1 < n
            and word == "埋"
            and parts[i + 1].text == "晒"
            and out
            and _can_host(out[-1].text)
        ):
            out[-1] = join(out[-1], _aspect_chunk("埋晒"))
            i += 2
            continue
        if word in ASPECT and out and _can_host(out[-1].text):
            out[-1] = join(out[-1], _aspect_chunk(word))
            i += 1
            continue
        peeled = _leading_aspect(word)
        if peeled and out and _can_host(out[-1].text):
            marker, rest = peeled
            out[-1] = join(out[-1], _aspect_chunk(marker))
            out.append(Chunk.of(rest))
            i += 1
            continue
        out.append(parts[i])
        i += 1
    return out


def _leading_aspect(word: str) -> tuple[str, str] | None:
    for marker in ("埋晒", "咗", "緊", "住", "埋", "晒"):
        if word.startswith(marker) and len(word) > len(marker):
            return marker, word[len(marker):]
    return None


def _fuse_ceotlei(parts: list[Chunk]) -> list[Chunk]:
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i].text == "出"
            and parts[i + 1].text == "嚟"
            and out
            and _can_host(out[-1].text)
        ):
            out[-1] = join(out[-1], tagged("出嚟", "directional", "DIR-ceotlei"))
            i += 2
            continue
        if parts[i].text == "嚟" and out and out[-1].text.endswith("出"):
            stem = out[-1].text[:-1]
            if stem and _can_host(stem):
                out[-1] = join(out[-1], tagged("嚟", "directional", "DIR-lei"))
                i += 1
                continue
        if parts[i].text == "出嚟" and out and _can_host(out[-1].text):
            out[-1] = join(out[-1], tagged("出嚟", "directional", "DIR-ceotlei"))
            i += 1
            continue
        out.append(parts[i])
        i += 1
    return out


def _is_verb_aspect(word: str) -> bool:
    return any(len(word) > len(suffix) and word.endswith(suffix) for suffix in ASPECT)


def _adjective_flags(parts: list[Chunk], tags: list[str]) -> list[bool]:
    stem_tags = _stem_tags([part.text for part in parts])
    return [
        _is_verb_aspect(word.text) or _is_property(word.text, tag, stem_tags)
        for word, tag in zip(parts, tags)
    ]


def _ge_joins(parts: list[Chunk], ge_at: int) -> bool:
    """Join 嘅 unless a sentence-final mark follows it."""
    from .ortho import SENTENCE_END

    if ge_at + 1 >= len(parts):
        return True
    return parts[ge_at + 1].text[0] not in SENTENCE_END


def rejoin_ge(parts: list[Chunk]) -> list[Chunk]:
    """Glue 嘅 onto a modifier, a pronoun, a localizer, or 合適."""
    if not parts or not any(part.text == "嘅" for part in parts):
        return parts
    tags = _tags([part.text for part in parts])
    adjectival = _adjective_flags(parts, tags)
    out: list[Chunk] = []
    i = 0
    n = len(parts)
    while i < n:
        if i + 1 < n and parts[i + 1].text == "嘅" and (
            parts[i].text in PRONOUNS
            or parts[i].text == "合適"
            or (parts[i].text in LOCALIZERS and _ge_joins(parts, i + 1))
        ):
            if parts[i].text in PRONOUNS:
                rule = "GE-poss-pron"
            elif parts[i].text in LOCALIZERS:
                rule = "GE-loc"
            else:
                rule = "GE-mod"
            out.append(join(parts[i], tagged("嘅", "structural", rule)))
            i += 2
            continue
        if (
            i + 2 < n
            and parts[i].text in DEGREE
            and adjectival[i + 1]
            and parts[i + 2].text == "嘅"
            and _ge_joins(parts, i + 2)
        ):
            out.append(
                join(
                    join(parts[i], parts[i + 1]),
                    tagged("嘅", "structural", "GE-mod"),
                )
            )
            i += 3
            continue
        if (
            i + 1 < n
            and adjectival[i]
            and parts[i + 1].text == "嘅"
            and _ge_joins(parts, i + 1)
        ):
            out.append(join(parts[i], tagged("嘅", "structural", "GE-mod")))
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out
