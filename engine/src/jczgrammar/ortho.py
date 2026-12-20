"""Character classes shared by the segmenter and the LaTeX mask.

The CJK pattern is the one `tools/canto_space.py` used. Spacing tests
lock it, so the escapes stay as they were.
"""

from __future__ import annotations

import re

NO_SPACE_BEFORE = set("，。：；？！、」』）)")
NO_SPACE_AFTER = set("「『（(")
SENTENCE_END = set("。！？")

HAN = r"\u3400-\u9fff"
CJK_OR_PUNCT = (
    r"\u3400-\u9fff"
    "，。：；？！、"
    "「」『』"
    "…"
)
RUN = re.compile(rf"[{CJK_OR_PUNCT}]+")
BETWEEN = re.compile(rf"(?<=[{CJK_OR_PUNCT}])[ \t]+(?=[{CJK_OR_PUNCT}])")
PLACEHOLDER = re.compile("\uE000(\\d+)\uE001")

# Private-use letters, seats, and combining tones. Used when a converted
# particle sits against a LaTeX brace, so the space the segmenter would
# have kept is still inserted.
BROAD = (
    HAN
    + r"\u0300-\u036f\u3099"
    + r"\uE000-\uF8FF"
    + r"\U000F0000-\U000FFFFD"
    + r"\U000100000-\U0010FFFD"
)
