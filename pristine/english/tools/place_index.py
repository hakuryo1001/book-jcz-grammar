#!/usr/bin/env python3
"""Place \\index marks in the chapter sources from the PDF's index.

usage: python3 tools/place_index.py [--dry] FILE...

Entries come from tools/pdfindex.py.  An index page number n (printed) is PDF
page n+10, located through the `% p.N` comments in FILE....  Each mark goes
right after a prose occurrence of the entry's key word on that page, or after
the first prose word of the page.  Ranges get |( and |) marks.
"""
import os
import re
import sys
import unicodedata

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import pdfindex  # noqa: E402

OFFSET = 10
STOP = set("the and of in for to a an as with versus from on by its is not".split())
SKIP_ENVS = ("tikzpicture", "array", "align", "align*", "gather", "gather*",
             "equation", "equation*", "cases")


def plain(s):
    s = re.sub(r"\\(emph|textbf|textsc|mathcal|mathsf|mathbb|mathrm)\{([^{}]*)\}", r"\2", s)
    s = re.sub(r"\\([A-Za-z]+)", r"\1", s)
    s = s.replace("$", "").replace("{", "").replace("}", "").replace("^", "")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return s.strip()


def mi_escape(s):
    return re.sub(r'([!@|"])', r'"\1', s)


def level_key(disp):
    srt = plain(disp).lower()
    if disp.startswith("$") or not srt or not srt[0].isalnum():
        srt = "*" + (srt or disp)
    if srt == disp:
        return mi_escape(disp)
    return mi_escape(srt) + "@" + mi_escape(disp)


def build():
    """-> list of (keystring, pages, see)."""
    out = []
    path = []
    for lvl, text in pdfindex.entries():
        term, pages, see = pdfindex.split(text)
        if lvl == 3 and term == "propositional logic 96":
            continue
        if term == "bivalent" and see:
            see = ("see", "interpretation, propositional logic")
        path = path[:lvl - 1] + [term]
        key = "!".join(level_key(t) for t in path)
        out.append((key, path[:], pages, see))
    return out


# ------------------------------------------------------------- source model

class Src:
    def __init__(self, fn):
        self.fn = fn
        self.lines = open(fn).read().split("\n")
        self.mask = self._mask()

    def _mask(self):
        """Per line: list of (start,end) prose spans where marks may go, or []"""
        res = []
        env = []
        dmath = False
        for ln in self.lines:
            spans = []
            st = ln.lstrip()
            for m in re.finditer(r"\\(begin|end)\{([^}]*)\}", ln):
                if m.group(1) == "begin":
                    env.append(m.group(2))
                elif env and env[-1] == m.group(2):
                    env.pop()
            if st.startswith(r"\["):
                dmath = True
            blocked = (dmath or any(e in SKIP_ENVS for e in env) or st.startswith("%")
                       or re.match(r"\\(chapter|section|subsection|subsubsection|begin|end|addcontentsline)\b", st)
                       or not st)
            if st.startswith(r"\]") or st.endswith(r"\]"):
                dmath = False
            if not blocked:
                # prose = outside $..$ and outside \cmd names and outside \section args
                i, inmath = 0, False
                start = 0
                for i, ch in enumerate(ln):
                    if ch == "$" and (i == 0 or ln[i - 1] != "\\"):
                        if not inmath and i > start:
                            spans.append((start, i))
                        inmath = not inmath
                        start = i + 1
                    if ch == "%" and (i == 0 or ln[i - 1] != "\\"):
                        if not inmath and i > start:
                            spans.append((start, i))
                        start = len(ln) + 1
                        break
                if not inmath and start < len(ln):
                    spans.append((start, len(ln)))
            res.append(spans)
        return res

    def pages(self):
        cur = None
        reg = {}
        for i, ln in enumerate(self.lines):
            m = re.match(r"% p\.(\d+)\s*$", ln)
            if m:
                cur = int(m.group(1))
                reg.setdefault(cur, [i, i])
            if cur is not None:
                reg[cur][1] = i
        return reg


def words_of(term):
    t = re.sub(r"\(.*?\)", " ", plain(term))
    ws = [w for w in re.findall(r"[A-Za-z][A-Za-z\-’']+", t) if w.lower() not in STOP]
    return sorted(ws, key=len, reverse=True)


def load_glossary():
    path = os.path.join(os.path.dirname(__file__), "..", "translation", "glossary.tsv")
    gloss = {}
    if not os.path.exists(path):
        return gloss
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3 or parts[0] == "english":
            continue
        gloss[parts[0].lower()] = (parts[1], parts[2])
    return gloss


def yue_level(term, gloss):
    hit = gloss.get(term.lower())
    if not hit:
        return level_key(term)
    can, jyut = hit
    return mi_escape(jyut or can) + "@" + mi_escape(can)


def find_spot(src, lo, hi, cands):
    """(line, col) right after a prose word; first try candidates."""
    for w in cands:
        if re.search(r"[\u4e00-\u9fff]", w):
            for i in range(lo, hi + 1):
                for a, b in src.mask[i]:
                    j = src.lines[i].find(w, a, b)
                    if j >= 0 and not _inside_cmdarg(src.lines[i], j):
                        return i, j + len(w), True
            continue
    for w in cands:
        stem = re.escape(w[:max(4, len(w) - 2)])
        rx = re.compile(r"(?<![\\A-Za-z])" + stem + r"[A-Za-z\-]*", re.I)
        for i in range(lo, hi + 1):
            for a, b in src.mask[i]:
                for m in rx.finditer(src.lines[i], a, b):
                    if _inside_cmdarg(src.lines[i], m.start()):
                        continue
                    return i, m.end(), True
    for i in range(lo, hi + 1):
        for a, b in src.mask[i]:
            m = re.compile(r"[A-Za-z]{2,}[.,;:]?").search(src.lines[i], a, b)
            if m and not _inside_cmdarg(src.lines[i], m.start()):
                return i, m.end(), False
    return None


def _inside_cmdarg(line, pos):
    """True if pos is a command name or inside the argument of a non-text command."""
    if pos > 0 and line[pos - 1] == "\\":
        return True
    depth, k = 0, pos - 1
    while k >= 0:
        if line[k] == "}":
            depth += 1
        elif line[k] == "{":
            if depth == 0:
                m = re.search(r"\\([A-Za-z]+)\*?(\[[^]]*\])?$", line[:k])
                if not m or m.group(1) not in ("emph", "textbf", "footnote", "textsc", "item", "textit"):
                    return True
            else:
                depth -= 1
        k -= 1
    return False


def main(argv):
    dry = "--dry" in argv
    yue = "--lang" in argv and "yue" in argv
    gloss = load_glossary() if yue else {}
    files = [a for a in argv if not a.startswith("--")]
    srcs = [Src(f) for f in files]
    where = {}
    for s in srcs:
        for p, (lo, hi) in s.pages().items():
            where.setdefault(p, (s, lo, hi))
    inserts = {}   # (src, line) -> list of (col, text)
    stats = {"word": 0, "fallback": 0, "nopage": 0}
    first_spot = None
    see_marks = []

    def put(pdfpage, mark, cands):
        loc = where.get(pdfpage)
        if not loc:
            stats["nopage"] += 1
            print("no page", pdfpage, mark, file=sys.stderr)
            return
        s, lo, hi = loc
        spot = find_spot(s, lo, hi, cands)
        k = pdfpage
        while spot is None and k > 0:      # page with no prose: use previous page
            k -= 1
            if k in where and where[k][0] is s:
                spot = find_spot(s, where[k][1], where[k][2], [])
        if spot is None:
            stats["nopage"] += 1
            return
        i, col, hit = spot
        stats["word" if hit else "fallback"] += 1
        inserts.setdefault((s, i), []).append((col, mark))

    for key, path, pages, see in build():
        if yue:
            key = "!".join(yue_level(t, gloss) for t in path)
            cands = []
            for t in (path[-1], path[0]):
                hit = gloss.get(t.lower())
                if hit and hit[0]:
                    cands.append(hit[0])
        else:
            cands = words_of(path[-1]) + (words_of(path[0]) if len(path) > 1 else [])
        for a, b in pages:
            if a == b:
                put(a + OFFSET, r"\index{%s}" % key, cands)
            else:
                put(a + OFFSET, r"\index{%s|(}" % key, cands)
                put(b + OFFSET, r"\index{%s|)}" % key, cands)
        if see:
            see_marks.append(r"\index{%s|%s{%s}}" % (key, see[0], see[1]))

    # cross references: after the first prose word of chapter 1
    s0 = next(s for s in srcs if any(re.match(r"\\chapter\{", l) for l in s.lines))
    lo = next(i for i, l in enumerate(s0.lines) if l.startswith(r"\chapter{"))
    spot = find_spot(s0, lo, len(s0.lines) - 1, [])
    inserts.setdefault((s0, spot[0]), []).append((spot[1], "%\n" + "%\n".join(see_marks) + "%\n"))

    for (s, i), lst in inserts.items():
        ln = s.lines[i]
        for col, mark in sorted(lst, key=lambda t: -t[0]):
            ln = ln[:col] + mark + ln[col:]
        s.lines[i] = ln
    print(stats, "see:", len(see_marks), file=sys.stderr)
    if not dry:
        for s in srcs:
            open(s.fn, "w").write("\n".join(s.lines))


if __name__ == "__main__":
    main(sys.argv[1:])
