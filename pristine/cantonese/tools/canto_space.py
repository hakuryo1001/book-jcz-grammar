#!/usr/bin/env python3
"""Insert spaces between Cantonese words in LaTeX prose.

PyCantonese segments the prose. Glossary headwords of two or more
characters stay one word. Math, comments, and \\index / \\label /
\\ref / \\cite / \\url are copied through unchanged.

    python3 tools/canto_space.py chapters-cantonese/1.tex
    python3 tools/canto_space.py
"""

import re
import sys
from pathlib import Path

import pycantonese

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY = ROOT / "translation" / "glossary.tsv"
CHAPTERS = ROOT / "chapters-cantonese"
DEFAULT_FILES = (
    ["preface.tex"]
    + [f"{n}.tex" for n in range(1, 11)]
    + ["answers.tex"]
)

# Commands whose arguments are labels or English index keys, not prose.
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

CJK_OR_PUNCT = (
    r"\u3400-\u9fff"
    "，。：；？！、"
    "「」『』"
    "…"
)
RUN = re.compile(rf"[{CJK_OR_PUNCT}]+")
BETWEEN = re.compile(
    rf"(?<=[{CJK_OR_PUNCT}])[ \t]+(?=[{CJK_OR_PUNCT}])"
)
NO_SPACE_BEFORE = set("，。：；？！、」』）)")
NO_SPACE_AFTER = set("「『（(")
PLACEHOLDER = re.compile("\uE000(\\d+)\uE001")
# One-character words the segmenter sometimes glues to a neighbour.
# 唔係、就係 stay together: both characters are function words.
EDGE = set("係嘅噉嚟喺咗呢嗰啲畀冇")
FUNC = EDGE | set("唔佢就緊過啦喇咪")
HAN = r"\u3400-\u9fff"


def load_terms():
    terms = []
    for i, line in enumerate(GLOSSARY.read_text(encoding="utf-8").splitlines()):
        if i == 0 or not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        term = parts[1].strip()
        if len(term) >= 2 and all("\u3400" <= ch <= "\u9fff" for ch in term):
            terms.append(term)
    # Longest first so 邏輯後承 wins over 邏輯.
    terms = sorted(set(terms), key=len, reverse=True)
    by_first = {}
    for term in terms:
        by_first.setdefault(term[0], []).append(term)
    return by_first


def escaped(text, i):
    slashes = 0
    k = i - 1
    while k >= 0 and text[k] == "\\":
        slashes += 1
        k -= 1
    return slashes % 2 == 1


def match_delim(text, i, open_c, close_c):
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


def skip_command_args(text, j):
    n = len(text)
    while j < n and text[j] in " \t\n*":
        j += 1
    if j < n and text[j] == "[":
        j = match_delim(text, j, "[", "]")
    while j < n and text[j] == "{":
        j = match_delim(text, j, "{", "}")
    return j


def mask(text):
    """Replace comments, math, and non-prose commands with placeholders."""
    slots = []
    out = []
    i = 0
    n = len(text)

    def park(chunk):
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
            m = re.match(r"\\[a-zA-Z@]+", text[i:])
            if m and m.group(0)[1:] in SKIP_COMMANDS:
                j = skip_command_args(text, i + len(m.group(0)))
                park(text[i:j])
                i = j
                continue
            # Keep the command name. Prose inside its braces is segmented.
            step = len(m.group(0)) if m else 2
            out.append(text[i : i + step])
            i += step
            continue
        out.append(text[i])
        i += 1
    return "".join(out), slots


def unmask(text, slots):
    def repl(m):
        return slots[int(m.group(1))]

    return PLACEHOLDER.sub(repl, text)


def peel_particle(word):
    """Split a function word off the edge of a content word."""
    if len(word) < 2:
        return [word]
    if len(word) == 2 and word[0] in FUNC and word[1] in FUNC:
        return [word]
    parts = []
    if word[0] in EDGE and word[1] not in FUNC:
        parts.append(word[0])
        word = word[1:]
    if len(word) >= 2 and word[-1] in EDGE and word[-2] not in FUNC:
        parts.append(word[:-1])
        parts.append(word[-1])
    else:
        parts.append(word)
    return parts


def segment_run(run, by_first):
    parts = []
    i = 0
    n = len(run)
    while i < n:
        hit = None
        for term in by_first.get(run[i], ()):
            if run.startswith(term, i):
                hit = term
                break
        if hit:
            parts.append(hit)
            i += len(hit)
            continue
        j = i + 1
        while j < n:
            if any(run.startswith(term, j) for term in by_first.get(run[j], ())):
                break
            j += 1
        for word in pycantonese.segment(run[i:j]):
            parts.extend(peel_particle(word))
        i = j
    return rejoin_ge(fuse_verbs(parts))


DEGREE = set("好更幾太最")
ASPECT = ("埋晒", "咗", "緊", "住", "過", "埋", "晒")
PRONOUNS = {"我", "你", "佢", "我哋", "你哋", "佢哋", "人哋", "自己", "大家", "邊個"}


def _can_host(token):
    """A verb can take 得, aspect, or 出嚟. A pronoun, particle, or mark cannot."""
    if not token or token in PRONOUNS or token in FUNC or token == "得":
        return False
    if token[0] in NO_SPACE_BEFORE or token[0] in NO_SPACE_AFTER:
        return False
    if token in ASPECT:
        return False
    return True


MODIFIER_TAGS = {"ADJ", "AUX"}
SENTENCE_END = set("。！？")
LOCALIZERS = {"入面", "出面", "上面", "下面", "前面", "後面", "裡面", "裏面", "中間"}
_ISOLATED = {}


def fuse_verbs(parts):
    """Fuse closed-class words, then aspect, then adverbial 嚟講."""
    if not parts:
        return parts
    tags = [tag for _, tag in pycantonese.pos_tag(parts, tagset="universal")]
    fused = _fuse_gewaa(parts, tags)
    fused = _fuse_copula(fused)
    fused = _fuse_m(fused)
    fused = _fuse_marker(fused, {"得"})
    fused = _fuse_aspect(fused)
    fused = _fuse_ceotlei(fused)
    fused = _fuse_leigoeng(fused)
    fused = _fuse_jatzen(fused)
    return fused


def _fuse_copula(parts):
    """但係、唔係、就係 are single words. Other uses of 係 stay separate."""
    out = []
    for word in parts:
        if word == "係" and out and out[-1] in {"但", "唔", "就"}:
            out[-1] += "係"
        else:
            out.append(word)
    return out


NEGATION = ("唔", "不")


def _stripped_stem(word):
    """Return the stem after a leading 唔/不 and one degree word, if either was there."""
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


def _stem_tags(words):
    stems = [stem for word in words if (stem := _stripped_stem(word))]
    found = {}
    if stems:
        for stem, (_, tag) in zip(
            stems, pycantonese.pos_tag(stems, tagset="universal")
        ):
            found[stem] = tag
    return found


def _isolated_tag(word):
    """The tag of a word on its own. Inside a sentence, 可能 is often called a noun."""
    if word not in _ISOLATED:
        _ISOLATED[word] = pycantonese.pos_tag([word], tagset="universal")[0][1]
    return _ISOLATED[word]


def _is_property(word, tag, stem_tags):
    """An adjective or an auxiliary used as one, including 唔/不/degree on the front."""
    if tag in MODIFIER_TAGS:
        return True
    stem = _stripped_stem(word)
    if stem and stem_tags.get(stem) in MODIFIER_TAGS:
        return True
    if tag == "NOUN" and _isolated_tag(word) in MODIFIER_TAGS:
        return True
    return False


def _fuse_m(parts):
    """唔/不 joins an adjective. Either one in front of a verb stays separate."""
    if not any(word in NEGATION for word in parts):
        return parts
    tags = [tag for _, tag in pycantonese.pos_tag(parts, tagset="universal")]
    stem_tags = _stem_tags(parts)
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            parts[i] in NEGATION
            and i + 1 < n
            and parts[i + 1] != "係"
            and _is_property(parts[i + 1], tags[i + 1], stem_tags)
        ):
            out.append(parts[i] + parts[i + 1])
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _fuse_jatzen(parts):
    """一陣先 is one adverb. 一陣 就 and 玩 一陣 stay separate."""
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if i + 1 < n and parts[i] == "一陣" and parts[i + 1] == "先":
            out.append("一陣先")
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _fuse_leigoeng(parts):
    """嚟講 is an adverbial ending on the word before it."""
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i] == "嚟"
            and parts[i + 1] == "講"
            and out
            and _can_host(out[-1])
        ):
            out[-1] += "嚟講"
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _fuse_gewaa(parts, tags):
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i] == "嘅"
            and parts[i + 1] == "話"
            and not (i > 0 and _possessive_host(parts[i - 1], tags[i - 1]))
        ):
            out.append("嘅話")
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def _possessive_host(word, tag):
    return word in PRONOUNS or tag == "NOUN"


def _fuse_marker(parts, markers):
    out = []
    for word in parts:
        if word in markers and out and _can_host(out[-1]):
            out[-1] += word
        else:
            out.append(word)
    return out


def _fuse_aspect(parts):
    out = []
    i = 0
    n = len(parts)
    while i < n:
        word = parts[i]
        if (
            i + 1 < n
            and word == "埋"
            and parts[i + 1] == "晒"
            and out
            and _can_host(out[-1])
        ):
            out[-1] += "埋晒"
            i += 2
            continue
        if word in ASPECT and out and _can_host(out[-1]):
            out[-1] += word
            i += 1
            continue
        # The segmenter sometimes glues the marker onto the next word: 講緊下面.
        peeled = _leading_aspect(word)
        if peeled and out and _can_host(out[-1]):
            marker, rest = peeled
            out[-1] += marker
            out.append(rest)
            i += 1
            continue
        out.append(word)
        i += 1
    return out


def _leading_aspect(word):
    for marker in ("埋晒", "咗", "緊", "住", "埋", "晒"):
        if word.startswith(marker) and len(word) > len(marker):
            return marker, word[len(marker):]
    return None


def _fuse_ceotlei(parts):
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if (
            i + 1 < n
            and parts[i] == "出"
            and parts[i + 1] == "嚟"
            and out
            and _can_host(out[-1])
        ):
            out[-1] += "出嚟"
            i += 2
            continue
        if parts[i] == "嚟" and out and out[-1].endswith("出"):
            stem = out[-1][:-1]
            if stem and _can_host(stem):
                out[-1] += "嚟"
                i += 1
                continue
        if parts[i] == "出嚟" and out and _can_host(out[-1]):
            out[-1] += parts[i]
            i += 1
            continue
        out.append(parts[i])
        i += 1
    return out


def _is_verb_aspect(word):
    return any(len(word) > len(suffix) and word.endswith(suffix) for suffix in ASPECT)


def _adjective_flags(parts, tags):
    """True for a modifier that 嘅 can join, including 唔/degree and verb-aspect."""
    stem_tags = _stem_tags(parts)
    return [
        _is_verb_aspect(word) or _is_property(word, tag, stem_tags)
        for word, tag in zip(parts, tags)
    ]


def _ge_joins(parts, ge_at):
    """Join 嘅 unless a sentence-final mark follows it."""
    if ge_at + 1 >= len(parts):
        return True
    return parts[ge_at + 1][0] not in SENTENCE_END


def rejoin_ge(parts):
    """Glue 嘅 onto a modifier, a pronoun, a localizer, or 合適."""
    if not parts or "嘅" not in parts:
        return parts
    tags = [tag for _, tag in pycantonese.pos_tag(parts, tagset="universal")]
    adjectival = _adjective_flags(parts, tags)
    out = []
    i = 0
    n = len(parts)
    while i < n:
        if i + 1 < n and parts[i + 1] == "嘅" and (
            parts[i] in PRONOUNS
            or parts[i] == "合適"
            or (parts[i] in LOCALIZERS and _ge_joins(parts, i + 1))
        ):
            out.append(parts[i] + "嘅")
            i += 2
            continue
        if (
            i + 2 < n
            and parts[i] in DEGREE
            and adjectival[i + 1]
            and parts[i + 2] == "嘅"
            and _ge_joins(parts, i + 2)
        ):
            out.append(parts[i] + parts[i + 1] + "嘅")
            i += 3
            continue
        if (
            i + 1 < n
            and adjectival[i]
            and parts[i + 1] == "嘅"
            and _ge_joins(parts, i + 1)
        ):
            out.append(parts[i] + "嘅")
            i += 2
            continue
        out.append(parts[i])
        i += 1
    return out


def join_parts(parts):
    out = []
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


def space_text(text, by_first):
    masked, slots = mask(text)
    masked = BETWEEN.sub("", masked)

    def repl(m):
        return join_parts(segment_run(m.group(0), by_first))

    spaced = RUN.sub(repl, masked)
    # A brace or a text command is not a word. Keep a space on either side
    # when Cantonese words sit against \\emph{...} and the like.
    spaced = re.sub(rf"(?<=[{HAN}])(\}}+)(?=[{HAN}])", r"\1 ", spaced)
    spaced = re.sub(rf"(?<=[{HAN}])(\\[a-zA-Z@]+)(?=\{{)", r" \1", spaced)
    spaced = re.sub(r"  +", " ", spaced)
    return unmask(spaced, slots)


def main(argv):
    by_first = load_terms()
    if argv:
        paths = [Path(p) for p in argv]
    else:
        paths = [CHAPTERS / name for name in DEFAULT_FILES]
    for path in paths:
        original = path.read_text(encoding="utf-8")
        spaced = space_text(original, by_first)
        path.write_text(spaced, encoding="utf-8")
        print(f"{path.name}: {len(original)} -> {len(spaced)}")


if __name__ == "__main__":
    main(sys.argv[1:])
