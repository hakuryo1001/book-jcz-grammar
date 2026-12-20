"""Assign a grammatical category and a rule id to each morpheme."""

from __future__ import annotations

from .fuse import (
    LOCALIZERS,
    PRONOUNS,
    _can_host,
    _is_property,
    _isolated_tag,
    _stem_tags,
    _tags,
)
from .latex import mask, unmask
from .lexicon import Entry, load_lexicon
from .models import Chunk, Morph, Token
from .ortho import BETWEEN, RUN, SENTENCE_END
from .policy import Policy, default_policy
from .segment import load_terms, segment_run

COMP_PREV = {
    "就係",
    "即係",
    "意思",
    "重點",
    "認為",
    "知道",
    "知",
    "覺得",
    "以為",
    "估計",
    "希望",
    "想",
    "代表",
    "話",
}
CL_HEADS = set("個本種次位隻條間度杯架部張封句套場件粒塊枝把對雙班份樣啲")
NUM = set("0123456789一二三四五六七八九十兩幾每半")
PUNCT = set("，。：；？！、」』）)「『（(…")
FREE_CATEGORIES = {
    "sfp",
    "negator",
    "copula",
    "pronoun",
    "coverb",
    "localizer",
    "adverbial",
    "directional",
    "question",
}
# Closed-class characters whose category depends on the neighbours.
SKIP_FREE = {
    "呢",
    "嗰",
    "嘅",
    "話",
    "咩",
    "過",
    "住",
    "得",
    "開",
    "落",
    "下",
    "吓",
    "晒",
    "埋",
    "緊",
    "咗",
    "親",
}

TEMPLATES: dict[str, tuple[tuple[str, str, str], ...]] = {
    "唔係": (("唔", "negator", "NEG-m"), ("係", "copula", "COP-hai")),
    "就係": (("就", "adverb", "ADV-zau"), ("係", "copula", "COP-hai")),
    "但係": (("但", "conjunction", "CONJ-daan"), ("係", "copula", "COP-hai")),
    "嘅話": (
        ("嘅", "structural", "GEWAA-cond"),
        ("話", "complementizer", "GEWAA-cond"),
    ),
    "之嘛": (("之嘛", "sfp", "SFP-zimaa"),),
}

WHOLE = {
    "出嚟": ("directional", "DIR-ceotlei"),
    "入嚟": ("directional", "DIR-japlei"),
    "入去": ("directional", "DIR-japheoi"),
    "返嚟": ("directional", "DIR-faanlei"),
    "返去": ("directional", "DIR-faanheoi"),
    "上嚟": ("directional", "DIR-soenglei"),
    "上去": ("directional", "DIR-soengheoi"),
    "落嚟": ("directional", "DIR-loklei"),
    "落去": ("directional", "DIR-lokheoi"),
    "過嚟": ("directional", "DIR-gwolei"),
    "嚟講": ("adverbial", "ADV-leigoeng"),
}

SUFFIXES: tuple[tuple[str, str, str], ...] = (
    ("嚟講", "adverbial", "ADV-leigoeng"),
    ("出嚟", "directional", "DIR-ceotlei"),
    ("入嚟", "directional", "DIR-japlei"),
    ("入去", "directional", "DIR-japheoi"),
    ("返嚟", "directional", "DIR-faanlei"),
    ("返去", "directional", "DIR-faanheoi"),
    ("上嚟", "directional", "DIR-soenglei"),
    ("上去", "directional", "DIR-soengheoi"),
    ("落嚟", "directional", "DIR-loklei"),
    ("落去", "directional", "DIR-lokheoi"),
    ("過嚟", "directional", "DIR-gwolei"),
    ("埋晒", "aspect", "ASP-maai-saai"),
    ("咗", "aspect", "ASP-zo"),
    ("緊", "aspect", "ASP-gan"),
    ("住", "aspect", "ASP-zyu"),
    ("過", "aspect", "ASP-gwo"),
    ("埋", "aspect", "ASP-maai"),
    ("晒", "aspect", "ASP-saai"),
    ("得", "structural", "DAK-pot"),
    ("嘅", "structural", "GE-mod"),
)

LEXICAL_BLOCK = {
    "要緊",
    "記住",
    "經過",
    "錯過",
    "覺得",
    "值得",
    "顯得",
    "懂得",
    "認得",
    "捨得",
    "難得",
    "記得",
}


def _ends_aspect(stem: str) -> bool:
    return any(
        len(stem) > len(suffix) and stem.endswith(suffix)
        for suffix in ("埋晒", "咗", "緊", "住", "過", "埋", "晒")
    )


def _host_ok(stem: str, suffix: str) -> bool:
    if suffix in {"咗", "嘅", "嚟講", "出嚟", "入嚟", "入去", "返嚟", "返去", "埋晒"}:
        return True
    if suffix in {"上嚟", "上去", "落嚟", "落去", "過嚟"}:
        return True
    if not _can_host(stem):
        return False
    tag = _isolated_tag(stem)
    return tag in {"VERB", "ADJ", "AUX"} or _is_property(stem, tag, _stem_tags([stem]))


def split_morph(text: str, nxt: str) -> tuple[Morph, ...]:
    """Peel grammatical affixes off a word the segmenter left glued together."""
    if text in LEXICAL_BLOCK:
        return (Morph(text),)
    if text in TEMPLATES:
        return tuple(Morph(hanzi, cat, rule) for hanzi, cat, rule in TEMPLATES[text])
    if text in WHOLE:
        category, rule = WHOLE[text]
        return (Morph(text, category, rule),)
    remaining = text
    peeled: list[Morph] = []
    while remaining and remaining not in LEXICAL_BLOCK:
        hit: tuple[str, str, str] | None = None
        for suffix, category, rule in SUFFIXES:
            if not (remaining.endswith(suffix) and len(remaining) > len(suffix)):
                continue
            stem = remaining[: -len(suffix)]
            if suffix == "嘅" and nxt and nxt[0] in SENTENCE_END:
                if stem != "合適" and not _ends_aspect(stem):
                    continue
            if stem in LEXICAL_BLOCK and suffix != "咗":
                continue
            if not _host_ok(stem, suffix):
                continue
            hit = (suffix, category, rule)
            break
        if hit is None:
            break
        suffix, category, rule = hit
        if suffix == "埋晒":
            peeled.append(Morph("晒", "aspect", "ASP-saai"))
            peeled.append(Morph("埋", "aspect", "ASP-maai"))
        else:
            peeled.append(Morph(suffix, category, rule))
        remaining = remaining[: -len(suffix)]
        nxt = ""
    morphs: list[Morph] = []
    if (
        remaining.startswith(("唔", "不"))
        and len(remaining) > 1
        and remaining not in {"唔係", "不係"}
    ):
        stem = remaining[1:]
        tag = _isolated_tag(stem)
        if _is_property(stem, tag, _stem_tags([stem])):
            rule = "NEG-m" if remaining[0] == "唔" else "NEG-bat"
            morphs.append(Morph(remaining[0], "negator", rule))
            remaining = stem
    if remaining:
        morphs.append(Morph(remaining))
    morphs.extend(reversed(peeled))
    return tuple(morphs)


def expand_chunk(chunk: Chunk, nxt: str) -> Chunk:
    if chunk.text in LEXICAL_BLOCK:
        return Chunk.of(chunk.text, locked=chunk.locked)
    if chunk.locked and all(
        morph.category == "content" and morph.rule_id is None for morph in chunk.morphs
    ):
        return chunk
    morphs: list[Morph] = []
    last = len(chunk.morphs) - 1
    for index, morph in enumerate(chunk.morphs):
        if morph.category != "content" or morph.rule_id:
            morphs.append(morph)
            continue
        following = nxt if index == last else ""
        morphs.extend(split_morph(morph.text, following))
    return Chunk(tuple(morphs), locked=False)


def refine_comparative(chunk: Chunk) -> Chunk:
    morphs: list[Morph] = []
    for index, morph in enumerate(chunk.morphs):
        if (
            morph.rule_id == "ASP-gwo"
            and index > 0
            and _isolated_tag(chunk.morphs[index - 1].text) == "ADJ"
        ):
            morphs.append(Morph("過", "comparative", "COMP-gwo"))
        else:
            morphs.append(morph)
    return Chunk(tuple(morphs), chunk.locked)


def _postverbal(prev: Chunk | None) -> bool:
    if prev is None or not _can_host(prev.text):
        return False
    if any(morph.category == "aspect" for morph in prev.morphs):
        return True
    return _isolated_tag(prev.text) in {"VERB", "ADJ", "AUX"}


def _free_entry(hanzi: str) -> Entry | None:
    if hanzi in SKIP_FREE:
        return None
    entries = load_lexicon().by_hanzi().get(hanzi, ())
    if len(entries) != 1:
        return None
    entry = entries[0]
    if entry.category not in FREE_CATEGORIES or len(entry.rule_ids) != 1:
        return None
    return entry


def _is_classifier(text: str, prev: str) -> bool:
    if load_lexicon().find_category(text, "classifier") is None:
        return False
    if not prev:
        return False
    return prev in {"呢", "嗰"} or prev[-1] in NUM or prev[0] in NUM


def classify_token(text: str, index: int, chunks: list[Chunk], tags: list[str]) -> Morph:
    prev = chunks[index - 1].text if index else ""
    nxt = chunks[index + 1].text if index + 1 < len(chunks) else ""
    prev_tag = tags[index - 1] if index else ""
    prev2 = chunks[index - 2].text if index >= 2 else ""
    prev2_tag = tags[index - 2] if index >= 2 else ""
    previous = chunks[index - 1] if index else None

    if text and all(ch in PUNCT for ch in text):
        return Morph(text, "punct")
    if text == "呢":
        if nxt in CL_HEADS or (nxt and nxt[0] in CL_HEADS):
            return Morph(text, "demonstrative", "NE-dem")
        if nxt[:1] in "，、,":
            return Morph(text, "topic", "NE-topic")
        if prev and (not nxt or nxt[:1] in SENTENCE_END):
            return Morph(text, "topic", "NE-topic")
        if not prev:
            return Morph(text, "demonstrative", "NE-dem")
        if nxt in {"係", "就", "唔", "好", "會", "可以", "都"} or nxt.startswith("就"):
            return Morph(text, "topic", "NE-topic")
        return Morph(text, "demonstrative", "NE-dem")
    if text == "嗰":
        return Morph(text, "demonstrative", "DEM-go")
    if text == "嘅":
        if not nxt or nxt[:1] in SENTENCE_END:
            return Morph(text, "structural", "GE-final")
        if prev in PRONOUNS:
            return Morph(text, "structural", "GE-poss-pron")
        if prev in LOCALIZERS:
            return Morph(text, "structural", "GE-loc")
        if prev_tag in {"VERB", "ADJ"}:
            return Morph(text, "structural", "GE-rel")
        if prev_tag == "NOUN" and prev2_tag == "VERB" and prev2 not in {"係", "喺"}:
            return Morph(text, "structural", "GE-rel")
        if prev_tag == "NOUN":
            return Morph(text, "structural", "GE-poss-noun")
        return Morph(text, "structural", "GE-rel")
    if text == "話":
        if prev in COMP_PREV or prev.endswith("就係") or prev.endswith("即係"):
            return Morph(text, "complementizer", "WAA-comp")
        return Morph(text, "content", "WAA-lex")
    if text == "咩":
        if not nxt or nxt[:1] in SENTENCE_END or nxt[:1] in "，、":
            return Morph(text, "sfp", "SFP-me")
        return Morph(text, "question", "WH-me")
    if text == "係":
        return Morph(text, "copula", "COP-hai")
    if text in {"唔", "冇", "未", "咪"}:
        rule = {"唔": "NEG-m", "冇": "NEG-mou", "未": "NEG-mei", "咪": "NEG-mai"}[text]
        return Morph(text, "negator", rule)
    if text in {"咗", "緊"}:
        rule = "ASP-zo" if text == "咗" else "ASP-gan"
        return Morph(text, "aspect", rule)
    if text in {"晒", "埋", "開", "吓", "親"} and _postverbal(previous):
        rule = {
            "晒": "ASP-saai",
            "埋": "ASP-maai",
            "開": "ASP-hoi",
            "吓": "ASP-haa",
            "親": "ASP-can",
        }[text]
        return Morph(text, "aspect", rule)
    if text == "住":
        return Morph(text, "content", "ZYU-verb")
    if text == "過":
        return Morph(text, "content", "GWO-verb")
    if text == "得":
        return Morph(text, "content", "DAK-word")
    if text in {"噉", "咁"}:
        rule = "GAM-dem" if text == "噉" else "GAM-so"
        return Morph(text, "structural", rule)
    if text == "啲":
        return Morph(text, "classifier", "CL-di")
    if _is_classifier(text, prev):
        entry = load_lexicon().find_category(text, "classifier")
        rule = entry.rule_ids[0] if entry else "CL"
        return Morph(text, "classifier", rule)
    found = _free_entry(text)
    if found is not None:
        return Morph(text, found.category, found.rule_ids[0])
    return Morph(text)


def label_free(chunks: list[Chunk], tags: list[str]) -> list[Chunk]:
    labeled: list[Chunk] = []
    for index, chunk in enumerate(chunks):
        if (
            len(chunk.morphs) == 1
            and chunk.morphs[0].category == "content"
            and chunk.morphs[0].rule_id is None
        ):
            morph = classify_token(chunk.morphs[0].text, index, chunks, tags)
            labeled.append(Chunk((morph,), chunk.locked))
        else:
            labeled.append(chunk)
    return labeled


def realize(morph: Morph, policy: Policy) -> Morph:
    lexicon = load_lexicon()
    entry = lexicon.find(morph.text, morph.rule_id)
    if entry is None:
        entry = lexicon.find_category(morph.text, morph.category)
    reading = entry.reading if entry else morph.jyutping
    rule = morph.rule_id or (entry.rule_ids[0] if entry else None)
    convert = bool(reading) and policy.allows(morph.category)
    return Morph(morph.text, morph.category, rule, reading, convert)


def analyze(chunks: list[Chunk], policy: Policy | None = None) -> list[Chunk]:
    policy = default_policy() if policy is None else policy
    expanded: list[Chunk] = []
    for index, chunk in enumerate(chunks):
        nxt = chunks[index + 1].text if index + 1 < len(chunks) else ""
        expanded.append(refine_comparative(expand_chunk(chunk, nxt)))
    tags = _tags([chunk.text for chunk in expanded]) if expanded else []
    labeled = label_free(expanded, tags)
    return [
        Chunk(tuple(realize(morph, policy) for morph in chunk.morphs), chunk.locked)
        for chunk in labeled
    ]


def flatten(chunks: list[Chunk]) -> list[Token]:
    tokens: list[Token] = []
    for chunk in chunks:
        for index, morph in enumerate(chunk.morphs):
            tokens.append(
                Token(
                    morph.text,
                    morph.jyutping,
                    morph.category,
                    morph.rule_id,
                    morph.convert,
                    bound=index > 0,
                )
            )
    return tokens


def parse(text: str, policy: Policy | None = None) -> list[Token]:
    """Tokenise Cantonese. Bound tokens belong to the same spaced word."""
    by_first = load_terms()
    masked, slots = mask(text)
    masked = BETWEEN.sub("", masked)
    tokens: list[Token] = []
    pos = 0
    for matched in RUN.finditer(masked):
        if matched.start() > pos:
            gap = unmask(masked[pos : matched.start()], slots)
            if gap:
                tokens.append(Token(gap, None, "other", None, False, False))
        chunks = analyze(segment_run(matched.group(0), by_first), policy)
        tokens.extend(flatten(chunks))
        pos = matched.end()
    if pos < len(masked):
        gap = unmask(masked[pos:], slots)
        if gap:
            tokens.append(Token(gap, None, "other", None, False, False))
    return tokens
