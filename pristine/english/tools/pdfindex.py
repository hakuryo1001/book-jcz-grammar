#!/usr/bin/env python3
"""Parse the PDF's index (pp.370-377) into entries.

Prints one entry per line: level<TAB>term<TAB>pages-or-see
"""
import re
import sys
import collections

import pymupdf

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import pdf2tex as P  # noqa: E402

FIRST, LAST = 370, 377
COLS = (111, 310)


def column_lines(page, pno):
    chars = [c for c in P.page_chars(page) if 112 < c.y < 695]
    for c in chars:
        c.page = pno
    out = []
    for base in COLS:
        cs = [c for c in chars if (c.x0 >= base - 5) == (base == COLS[1]) or
              (base == COLS[0] and c.x0 < COLS[1] - 5)]
        cs = [c for c in cs if (c.x0 < COLS[1] - 5) == (base == COLS[0])]
        big = [c for c in cs if c.size >= 9 and c.c.strip()]
        rows = collections.defaultdict(list)
        for c in big:
            rows[round(c.y)].append(c)
        merged = []
        for k in sorted(rows):
            if merged and k - merged[-1][0] <= 3:
                merged[-1][1].extend(rows[k])
            else:
                merged.append([k, list(rows[k])])
        for c in cs:
            if c.size >= 9 and c.c.strip():
                continue
            near = [m for m in merged if -2 <= m[0] - c.y < 7]
            if near:
                m = min(near, key=lambda m: abs(m[0] - c.y))
                if c.c.strip() and c.y < m[0] - 1.3:
                    c.vpos = "sup"
                elif c.c.strip() and c.y > m[0] + 1.3:
                    c.vpos = "sub"
                m[1].append(c)
        for _, cl in merged:
            if not any(c.c.strip() for c in cl):
                continue
            ln = P.Line(cl, pno)
            out.append((base, ln))
    return out


def render(ln):
    toks = [("sp", None) if s == "col" else (s, c) for s, c in P.line_tokens(ln)]
    return P.render_tokens(toks)


def entries():
    doc = pymupdf.open(P.PDF)
    P.build_corpus(doc)
    raw = []   # [level, text]
    for pno in range(FIRST, LAST + 1):
        for base, ln in column_lines(doc[pno - 1], pno):
            text = render(ln)
            if pno == FIRST and "Index" in text:
                continue
            off = ln.x0 - base
            if off > 35:
                prev = raw[-1]
                left = prev[1]
                if left.endswith("-") and re.search(r"[A-Za-z]-$", left):
                    l = re.search(r"(\S+)-$", left).group(1)
                    r = re.match(r"(\S+)", text).group(1)
                    if P.join_hyphen(l + "-", r):
                        prev[1] = left[:-1] + text
                    else:
                        prev[1] = left + text
                elif left.endswith("–"):
                    prev[1] = left + text
                else:
                    prev[1] = left + " " + text
            else:
                raw.append([1 if off < 10 else 2 if off < 25 else 3, text])
    return raw


PAGES_RE = re.compile(r",\s*((?:\d+(?:–\d+)?)(?:,\s*\d+(?:–\d+)?)*)\s*$")
SEE_RE = re.compile(r",?\s*\\emph\{see( also)?\}\s*(.+)$|,?\s*see( also)?\s+(.+)$")


def split(text):
    m = SEE_RE.search(text)
    see = None
    if m:
        see = ("seealso" if (m.group(1) or m.group(3)) else "see", (m.group(2) or m.group(4)).strip())
        text = text[:m.start()]
    m = PAGES_RE.search(text)
    pages = []
    if m:
        for part in m.group(1).split(","):
            part = part.strip()
            if "–" in part:
                a, b = part.split("–")
                if len(b) < len(a):
                    b = a[:len(a) - len(b)] + b
                pages.append((int(a), int(b)))
            else:
                pages.append((int(part), int(part)))
        text = text[:m.start()]
    return text.strip().rstrip(","), pages, see


if __name__ == "__main__":
    for lvl, t in entries():
        term, pages, see = split(t)
        print("%d\t%s\t%s\t%s" % (lvl, term, pages, see or ""))
