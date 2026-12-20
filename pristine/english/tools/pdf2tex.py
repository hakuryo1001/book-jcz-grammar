#!/usr/bin/env python3
"""Draft LaTeX from materials/logic_for_philosophy.pdf (Sider 2009).

Usage: python3 tools/pdf2tex.py FIRST LAST > draft.tex

Works at character level with PyMuPDF.  Fonts decide markup (Janson italic ->
\\emph, Garamond / MathDesign / LASY / txsyc -> math), x positions decide
paragraphs (body x~110.9, first-line indent x~128.4), and vertical gaps decide
display blocks.  Running heads and page numbers are dropped, hyphenation at
line ends is joined, footnotes are attached at their markers.  Each PDF page
starts with a "% p.N" comment line.  Displays, tables and figures come out as
drafts marked "% CHECK" that must be finished by hand against the PDF page.
"""
import collections
import os
import re
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "..", "materials", "logic_for_philosophy.pdf")

BODY_X = 110.9
INDENT_X = 128.4
LEADING = 14.45

# ---------------------------------------------------------------- fonts


def kind_of(font):
    f = font.split("+")[-1]
    if f.startswith("JansonTextLTStd"):
        if "BoldItalic" in f:
            return "bi"
        if "Bold" in f:
            return "bf"
        if "Italic" in f:
            return "it"
        return "rm"
    if f.startswith("NimbusRomNo9L"):
        return "rm"
    if f.startswith("NimbusMonL"):
        return "tt"
    if f.startswith("NimbusSanL"):
        return "msf"
    if f.startswith(("XY", "LCIRCLE", "LINE")):
        return "fig"
    return "math"


MATH_SYM = {
    "→": r"\to", "∼": r"\sim", "∧": r"\wedge", "∀": r"\forall", "∃": r"\exists",
    "∨": r"\vee", "↔": r"\leftrightarrow", "·": r"\cdot", "〈": r"\langle", "\u2329": r"\langle", "\u27e8": r"\langle", "\u232a": r"\rangle", "\u27e9": r"\rangle",
    "〉": r"\rangle", "∈": r"\in", "{": r"\{", "}": r"\}", "′": "'",
    "⊢": r"\vdash", "⇒": r"\Rightarrow", "∗": "*", "⪯": r"\preceq",
    "•": r"\bullet", "△": r"\triangle", "\u0338": r"\not", "∪": r"\cup",
    "−": "-", "|": "|", "⊥": r"\bot", "≤": r"\leq", "×": r"\times",
    "⊆": r"\subseteq", "≥": r"\geq", "∞": r"\infty", "∩": r"\cap",
    "▽": r"\triangledown", "⊕": r"\oplus", "↓": r"\downarrow", "≺": r"\prec",
    "⊃": r"\supset", "¬": r"\neg", "≡": r"\equiv",
    "φ": r"\phi", "ψ": r"\psi", "α": r"\alpha", "χ": r"\chi", "β": r"\beta",
    "ι": r"\iota", "γ": r"\gamma", "λ": r"\lambda", "δ": r"\delta",
    "π": r"\pi", "κ": r"\kappa", "Γ": r"\Gamma", "∆": r"\Delta",
    "Π": r"\Pi", "Σ": r"\Sigma", "⊨": r"\vDash", "⊭": r"\nvDash",
    "∅": r"\varnothing", "⊬": r"\nvdash", "⌜": r"\ulcorner", "⌝": r"\urcorner",
    "#": r"\#", "†": r"\dagger", "…": r"\ldots", "%": r"\%",
}


def math_token(c, font):
    """LaTeX for one math-font character."""
    f = font.split("+")[-1]
    if f.startswith(("LASY", "LASYB")):
        return {"2": r"\Box", "3": r"\Diamond"}.get(c, c)
    if f.startswith("txsyc"):
        return {"\x80": r"\boxright", "\x84": r"\diamondright", "J": r"\strictif"}.get(c, c)
    if f.startswith("MSBM"):
        return r"\mathbb{%s}" % c
    if "Symbol" in f and c.isalpha() and c.isascii():
        return r"\mathcal{%s}" % c
    if "Extension" in f:
        return {"\uf8f1": r"\BRACE", "\uf8f2": r"\BRACE", "\uf8f3": r"\BRACE",
                "\uf8f4": "", "\uf8fc": r"\BRACE", "\uf8fd": r"\BRACE",
                "\uf8fe": r"\BRACE"}.get(c, c)
    if f.startswith("GaramondNo8-Reg") and c.isalpha():
        return r"\mathrm{%s}" % c
    if f.startswith("GaramondNo8-Med"):
        return r"\mathbf{%s}" % c
    if f.startswith("NimbusSanL") and c.isalpha():
        return r"\mathsf{%s}" % c
    return MATH_SYM.get(c, c)


TEXT_ESC = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\^{}",
    "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl",
}

# ---------------------------------------------------------------- hyphenation

_dict = None


def words():
    global _dict
    if _dict is None:
        _dict = set()
        try:
            with open("/usr/share/dict/words") as fh:
                _dict = {w.strip().lower() for w in fh}
        except OSError:
            pass
    return _dict


CORPUS = collections.Counter()
CORPUS_HY = collections.Counter()


def build_corpus(doc):
    for p in doc:
        for line in p.get_text("text").splitlines():
            toks = line.split()
            for t in toks[:-1]:
                t = t.strip("“”‘’.,;:!?()[]").replace("ﬁ", "fi").replace("ﬂ", "fl")
                if "-" in t:
                    parts = t.lower().split("-")
                    for i in range(len(parts) - 1):
                        CORPUS_HY[parts[i] + "-" + parts[i + 1]] += 1
                CORPUS[t.lower()] += 1


def _isword(w):
    w = w.lower()
    d = words()
    if w in d:
        return True
    for suf, rep in (("s", ""), ("es", ""), ("ed", ""), ("ed", "e"), ("ing", ""), ("ing", "e"), ("ly", "")):
        if w.endswith(suf) and w[: -len(suf)] + rep in d:
            return True
    return False


def join_hyphen(left, right):
    """left ends with '-'.  True -> drop the hyphen."""
    a = re.findall(r"[A-Za-z]+$", left[:-1])
    b = re.findall(r"^[A-Za-z]+", right)
    if not a or not b:
        return False
    a, b = a[0], b[0]
    whole = (a + b).lower()
    hy = (a + "-" + b).lower()
    if CORPUS_HY[hy] > CORPUS[whole]:
        return False
    if CORPUS[whole] or _isword(whole):
        return True
    if re.search(r"[A-Za-z]-[A-Za-z]+-$", left):
        return False
    if b[0].isupper():
        return False
    if _isword(a) and _isword(b) and len(a) > 2 and len(b) > 2:
        return False
    return True

# ---------------------------------------------------------------- page model


class Ch:
    __slots__ = ("c", "x0", "x1", "y", "size", "kind", "font", "vpos", "forced", "page")

    def __init__(self, c, x0, x1, y, size, kind, font):
        self.c, self.x0, self.x1, self.y = c, x0, x1, y
        self.size, self.kind, self.font = size, kind, font
        self.vpos = "base"
        self.forced = False
        self.page = 0


class Line:
    def __init__(self, chars, page):
        self.chars = sorted(chars, key=lambda c: c.x0)
        self.page = page
        ink = [c for c in self.chars if c.c.strip()] or self.chars
        self.x0 = min(c.x0 for c in ink)
        self.x1 = max(c.x1 for c in ink)
        big = [c for c in ink if c.size >= 9]
        sizes = collections.Counter(round(c.size) for c in (big or ink))
        self.size = sizes.most_common(1)[0][0]
        bases = collections.Counter(round(c.y, 1) for c in (big or ink))
        self.y = bases.most_common(1)[0][0]
        kinds = collections.Counter(c.kind for c in ink)
        self.kinds = kinds
        self.text = "".join(c.c for c in self.chars)

    @property
    def mathonly(self):
        k = self.kinds
        n = sum(k.values())
        prose = k["rm"] + k["it"] + k["bf"] + k["bi"]
        return n and prose <= 2 and (k["math"] + k["msf"]) > 0

    def __repr__(self):
        return "L(p%d y=%.1f x=%.1f-%.1f %s)" % (self.page, self.y, self.x0, self.x1, self.text[:40])


def page_chars(page):
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            for s in l["spans"]:
                k = kind_of(s["font"])
                for c in s["chars"]:
                    x0, _, x1, _ = c["bbox"]
                    out.append(Ch(c["c"], x0, x1, c["origin"][1], s["size"], k, s["font"]))
    return out


RULES = {}


def page_rules(page, pno):
    """Short horizontal strokes (fraction bars)."""
    rs = []
    for d in page.get_drawings():
        r = d["rect"]
        if r.height < 1.3 and 2 < r.width < 45:
            rs.append(r)
    RULES[pno] = rs


def page_lines(page, pno):
    chars = page_chars(page)
    page_rules(page, pno)
    for c in chars:
        c.page = pno
    # running head (baseline ~103.9) and page number (~700)
    chars = [c for c in chars if 112 < c.y < 695]
    dropcap = [c for c in chars if c.size > 30]
    chars = [c for c in chars if c.size <= 30]
    figs = [c for c in chars if c.kind == "fig"]
    chars = [c for c in chars if c.kind != "fig"]
    main = [c for c in chars if c.size >= 9.0 and c.c.strip()]
    small = [c for c in chars if c.size < 9.0 or not c.c.strip()]
    main.sort(key=lambda c: c.y)
    clusters = []
    for c in main:
        if clusters and c.y - clusters[-1][-1].y <= 1.3:
            clusters[-1].append(c)
        else:
            clusters.append([c])
    # clusters a few points off a bigger line are its sub/superscripts
    def base(cl):
        return collections.Counter(round(c.y, 1) for c in cl).most_common(1)[0][0]

    def ink(cl):
        return [c for c in cl if c.c.strip()]

    changed = True
    while changed:
        changed = False
        for i, cl in enumerate(clusters):
            ic = ink(cl)
            if not ic:
                continue
            yc = base(cl)
            for j, other in enumerate(clusters):
                if i == j:
                    continue
                io = ink(other)
                d = yc - base(other)
                if (1.3 < abs(d) <= 5.2 and len(io) > len(ic)
                        and min(c.x0 for c in io) - 25 <= min(c.x0 for c in ic)
                        and max(c.x1 for c in ic) <= max(c.x1 for c in io) + 25):
                    for c in cl:
                        c.vpos = "sup" if d < 0 else "sub"
                        c.forced = True
                    other.extend(cl)
                    del clusters[i]
                    changed = True
                    break
            if changed:
                break
    lines = [Line(cl, pno) for cl in clusters]
    orphans = []
    for c in small:
        best, bd = None, 99
        for ln in lines:
            d = c.y - ln.y
            if -6.5 <= d <= 4.8 and ln.x0 - 40 <= c.x0 <= ln.x1 + 40:
                if abs(d) < bd:
                    best, bd = ln, abs(d)
        if best is None:
            if c.c.strip():
                orphans.append(c)
        else:
            best.chars.append(c)
    for ln in lines:
        ln.chars.sort(key=lambda c: c.x0)
        for c in ln.chars:
            if c.size < 0.86 * ln.size and c.c.strip() and not c.forced:
                d = c.y - ln.y
                if d < -1.2:
                    c.vpos = "sup"
                elif d > 0.8:
                    c.vpos = "sub"
        ln.text = "".join(c.c for c in ln.chars)
    # orphan small chars form their own lines
    orphans.sort(key=lambda c: c.y)
    ocl = []
    for c in orphans:
        if ocl and c.y - ocl[-1][-1].y <= 1.3:
            ocl[-1].append(c)
        else:
            ocl.append([c])
    for cl in ocl:
        lines.append(Line(cl, pno))
    if dropcap:
        lines.sort(key=lambda l: l.y)
        dc = dropcap[0]
        done = False
        for ln in lines:
            if dc.y - 2 * LEADING - 3 <= ln.y <= dc.y + 3 and ln.x0 > dc.x1 - 2:
                if not done:
                    d = Ch(dc.c, ln.x0 - 8, ln.x0 - 1, ln.y, ln.size, "rm", "Janson")
                    ln.chars.insert(0, d)
                    ln.text = dc.c + ln.text
                    ln.dropcap = True
                    done = True
                else:
                    ln.afterdrop = True
    lines.sort(key=lambda l: (l.y, l.x0))
    figlines = []
    if figs:
        ys = sorted(c.y for c in figs)
        figlines = [(min(ys), max(ys))]
    return lines, figlines

# ---------------------------------------------------------------- rendering


def seg_of(c):
    if c.kind == "msf":
        return "math"
    if c.kind == "math":
        return "math"
    if c.kind in ("rm", "it", "bf", "bi", "tt"):
        if c.vpos == "sup":
            if c.c.isdigit():
                return "fn"
            return "tsup"
        return c.kind
    return "rm"


COL_GAP = 14.0


def line_tokens(ln):
    """List of (seg, char-object) with implicit spaces and column gaps."""
    toks = []
    prev = None          # last ink char
    spaced = False
    full = is_body_left(ln.x0) and ln.x1 > 494
    for c in ln.chars:
        if c.c == " " or not c.c.strip():
            spaced = True
            continue
        if prev is not None:
            gap = c.x0 - prev.x1
            if gap > COL_GAP and not full and c.vpos == "base":
                toks.append(("col", None))
            elif c.c in ",.;:)’”!?" and gap < 0.4 * ln.size and prev.kind == "math":
                pass
            elif seg_of(c) == "tsup":
                pass
            elif spaced or (gap > 0.17 * ln.size and prev.vpos == "base"
                            and (c.vpos == "base" or prev.kind != "math")):
                toks.append(("sp", None))
        spaced = False
        toks.append((seg_of(c), c))
        prev = c
    return toks


def _frac_groups(chars):
    """Split math chars into items: ('c', ch) or ('frac', num, den)."""
    items = []
    i = 0
    while i < len(chars):
        c = chars[i]
        if c.vpos in ("sup", "sub"):
            j = i
            while j < len(chars) and chars[j].vpos in ("sup", "sub"):
                j += 1
            grp = chars[i:j]
            x0 = min(g.x0 for g in grp)
            x1 = max(g.x1 for g in grp)
            rule = None
            for r in RULES.get(c.page, []):
                ybase = max(g.y for g in grp if g.vpos == "sub") if any(g.vpos == "sub" for g in grp) else c.y
                if r.x0 - 1.5 <= x0 and x1 <= r.x1 + 1.5 and ybase - 12 <= r.y0 <= ybase + 1:
                    rule = r
                    break
            if rule is not None and any(g.vpos == "sup" for g in grp) and any(g.vpos == "sub" for g in grp):
                # split into consecutive fractions by rule
                rules = sorted([r for r in RULES.get(c.page, []) if r.x0 - 1.5 <= x1 and r.x1 + 1.5 >= x0
                                and abs(r.y0 - rule.y0) < 2], key=lambda r: r.x0)
                for r in rules:
                    num = [g for g in grp if g.vpos == "sup" and r.x0 - 1.5 <= g.x0 and g.x1 <= r.x1 + 1.5]
                    den = [g for g in grp if g.vpos == "sub" and r.x0 - 1.5 <= g.x0 and g.x1 <= r.x1 + 1.5]
                    items.append(("frac", num, den))
                i = j
                continue
        items.append(("c", c))
        i += 1
    return items


def _plain(chars):
    out = []
    k = 0
    while k < len(chars):
        c = chars[k]
        if c.c == "." and k + 2 < len(chars) and chars[k + 1].c == "." and chars[k + 2].c == ".":
            out.append(r"\ldots")
            k += 3
            continue
        if c.c == "∈" and k + 1 < len(chars) and chars[k + 1].c == "/":
            out.append(r"\notin")
            k += 2
            continue
        out.append(math_token(c.c, c.font))
        k += 1
    return out


def _join(toks):
    s = ""
    for t in toks:
        if s and re.search(r"\\[A-Za-z]+$", s) and re.match(r"[A-Za-z0-9]", t):
            s += " "
        s += t
    return s


def render_math(chars):
    items = _frac_groups(chars)
    out = []
    mode = "base"
    i = 0
    while i < len(items):
        it = items[i]
        if it[0] == "frac":
            if mode != "base":
                out.append("}")
                mode = "base"
            out.append(r"\frac{%s}{%s}" % (_join(_plain(it[1])), _join(_plain(it[2]))))
            i += 1
            continue
        c = it[1]
        v = c.vpos
        if v != mode:
            if mode != "base":
                out.append("}")
            if v == "sup":
                j = i
                while j < len(items) and items[j][0] == "c" and items[j][1].vpos == "sup":
                    j += 1
                grp = [x[1].c for x in items[i:j]]
                if all(g == "′" for g in grp):
                    out.append("'" * len(grp))
                    i = j
                    mode = "base"
                    continue
                out.append("^{")
            elif v == "sub":
                out.append("_{")
            mode = v
        # collect a run of same-vpos plain chars
        j = i
        while j < len(items) and items[j][0] == "c" and items[j][1].vpos == v:
            j += 1
        out.extend(_plain([x[1] for x in items[i:j]]))
        i = j
    if mode != "base":
        out.append("}")
    toks = []
    for t in out:
        if toks and toks[-1] == r"\not" and t == "=":
            toks[-1] = r"\neq"
            continue
        if toks and toks[-1] == r"\not" and t == r"\in":
            toks[-1] = r"\notin"
            continue
        toks.append(t)
    s = _join(toks)
    for _ in range(6):
        s = re.sub(r"\\mathrm\{(\w+)\}\\mathrm\{(\w+)\}", r"\\mathrm{\1\2}", s)
        s = re.sub(r"\\mathsf\{(\w+)\}\\mathsf\{(\w+)\}", r"\\mathsf{\1\2}", s)
        s = re.sub(r"\\mathbf\{(\w+)\}\\mathbf\{(\w+)\}", r"\\mathbf{\1\2}", s)
    s = re.sub(r"_\{(\w)\}", r"_\1", s)
    s = re.sub(r"\^\{(\w)\}", r"^\1", s)
    return s


def esc_text(s):
    return "".join(TEXT_ESC.get(ch, ch) for ch in s)


def render_tokens(toks, footnotes=None, page=None):
    """Tokens of a paragraph -> LaTeX string."""
    # group runs
    runs = []
    for seg, c in toks:
        if seg == "sp":
            runs.append(["sp", []])
            continue
        if seg == "col":
            runs.append(["col", []])
            continue
        if runs and runs[-1][0] == seg and seg != "fn":
            runs[-1][1].append(c)
        elif seg == "fn" and runs and runs[-1][0] == "fn":
            runs[-1][1].append(c)
        else:
            runs.append([seg, [c]])
    # styled runs absorb the spaces between them
    SPC = Ch(" ", 0, 0, 0, 12, "rm", "")
    k = 1
    while k < len(runs) - 1:
        if (runs[k][0] == "sp" and runs[k - 1][0] == runs[k + 1][0]
                and runs[k - 1][0] in ("it", "bf", "bi", "tt")):
            runs[k - 1][1].extend([SPC] + runs[k + 1][1])
            del runs[k:k + 2]
        else:
            k += 1
    # math absorbs spaces between math runs
    merged = []
    for r in runs:
        merged.append(r)
        while (len(merged) >= 3 and merged[-1][0] == "math" and merged[-2][0] == "sp"
               and merged[-3][0] == "math"):
            m = merged.pop()
            merged.pop()
            merged[-1][1].extend(m[1])
        if len(merged) >= 2 and merged[-1][0] == "math" and merged[-2][0] == "math":
            m = merged.pop()
            merged[-1][1].extend(m[1])
    out = []
    for seg, cs in merged:
        if seg == "sp":
            if out and not out[-1].endswith(" "):
                out.append(" ")
        elif seg == "col":
            out.append(" & ")
        elif seg == "math":
            out.append("$" + render_math(cs) + "$")
        elif seg == "fn":
            n = int("".join(c.c for c in cs))
            txt = None
            if footnotes is not None:
                txt = footnotes.pop((page, n), None)
                if txt is None:
                    for (pp, nn) in list(footnotes):
                        if nn == n and abs(pp - page) <= 1:
                            txt = footnotes.pop((pp, nn))
                            break
            if txt is None:
                out.append(r"\footnote{%% CHECK missing footnote %d}" % n)
            else:
                out.append(r"\footnote{" + txt + "}")
        elif seg == "tsup":
            out.append(r"\textsuperscript{" + esc_text("".join(c.c for c in cs)) + "}")
        else:
            t = esc_text("".join(c.c for c in cs))
            if seg == "it":
                out.append(r"\emph{" + t + "}")
            elif seg == "bf":
                out.append(r"\textbf{" + t + "}")
            elif seg == "bi":
                out.append(r"\textbf{\emph{" + t + "}}")
            elif seg == "tt":
                out.append(r"\texttt{" + t + "}")
            else:
                out.append(t)
    s = "".join(out)
    for cmd in ("emph", "textbf"):
        s = re.sub(r"\\%s\{([^{}]*)\}( ?)\\%s\{" % (cmd, cmd), r"\\%s{\1\2" % cmd, s)
    s = re.sub(r"\$\s*\$", " ", s)
    s = re.sub(r"\\emph\{ \}", " ", s)
    s = re.sub(r" {2,}", " ", s)
    return s.strip()


def join_line_tokens(lines):
    """Concatenate tokens of consecutive lines with hyphen / dash joining."""
    toks = []
    for ln in lines:
        t = line_tokens(ln)
        while t and t[0][0] == "sp":
            t.pop(0)
        while t and t[-1][0] == "sp":
            t.pop()
        if toks:
            last = [c.c for s, c in toks[-12:] if c is not None]
            lastword = "".join(last).split(" ")[-1] if last else ""
            ltxt = "".join(" " if c is None else c.c for s, c in toks[-30:])
            rtxt = "".join(" " if c is None else c.c for s, c in t[:30])
            endc = toks[-1][1].c if toks[-1][1] is not None else ""
            if endc == "-" and toks[-1][0] in ("rm", "it", "bf") and join_hyphen(ltxt, rtxt):
                toks.pop()
            elif endc in "—–" or endc == "-" or (rtxt[:1] == "—"):
                pass
            else:
                toks.append(("sp", None))
        toks.extend(t)
    return toks

# ---------------------------------------------------------------- structure


def is_body_left(x):
    return 107.0 <= x <= 113.8


def is_indent(x):
    return 125.5 <= x <= 131.5


HEAD_RE = re.compile(r"^(\d+(\.\d+)*)\s+")


def classify(lines, pno, chapter_page):
    """Annotate each line with role."""
    for i, ln in enumerate(lines):
        bold = ln.kinds["bf"] + ln.kinds["bi"]
        ink = sum(ln.kinds.values())
        ln.role = None
        if ln.size >= 22:
            ln.role = "chap"
        elif ln.size >= 16 and bold >= 0.5 * ink:
            ln.role = "sec"
        elif 13.5 <= ln.size < 16 and bold >= 0.5 * ink:
            ln.role = "subsec"
        elif ln.size <= 10.7:
            ln.role = "fn"
        else:
            ln.role = "body"


def split_footnotes(lines):
    """Footnote lines are the run of small lines at the page bottom."""
    body, fns = [], []
    k = len(lines)
    while k > 0 and lines[k - 1].role == "fn":
        k -= 1
    return lines[:k], lines[k:]


def parse_footnotes(fnlines, pno, store, last):
    cur = last
    for ln in fnlines:
        ch = ln.chars
        lead = []
        j = 0
        while j < len(ch) and (ch[j].vpos == "sup" or (ch[j].size < 8 and ch[j].c.isdigit())):
            lead.append(ch[j].c)
            j += 1
        num = "".join(lead).strip()
        if num.isdigit():
            for c in ch[:j]:
                c.vpos = "x"
            ln.chars = ch[j:]
            cur = [(pno, int(num)), [ln]]
            store.append(cur)
        elif cur is not None:
            cur[1].append(ln)
    return cur


def blocks_of(lines):
    blocks = []
    for ln in lines:
        if blocks:
            prev = blocks[-1][-1]
            gap = ln.y - prev.y
            if gap <= LEADING + 1.6 and prev.role == ln.role == "body":
                blocks[-1].append(ln)
                continue
        blocks.append([ln])
    return blocks


ITEM_RE = re.compile(r"^\s*(\(?[0-9ivx]{1,4}\)|[a-z]\)\**|\([a-z]\)|[0-9]+\.)\s")


def prose_block(bl):
    """True if the block reads as running text."""
    if any(not (is_body_left(l.x0) or is_indent(l.x0) or getattr(l, "dropcap", False)
                or getattr(l, "afterdrop", False)) for l in bl):
        return False
    if bl[0].text.strip().startswith(("·", "•")):
        return False
    if len(bl) == 1:
        l = bl[0]
        if l.mathonly and not is_body_left(l.x0):
            return False
        if any(s == "col" for s, _ in line_tokens(l)):
            return False
        return True
    full = sum(1 for l in bl if l.x1 > 480)
    return full >= len(bl) / 2


def emit_display(subs, fnstore):
    """Draft LaTeX for a display unit (list of sub-blocks of lines)."""
    if subs and isinstance(subs[0], Line):
        subs = [subs]
    lines = [l for b in subs for l in b]
    has_col = any(any(s == "col" for s, _ in line_tokens(l)) for l in lines)
    if has_col:
        rows = [render_tokens(line_tokens(l), fnstore, l.page) for l in lines]
        ncol = max(r.count(" & ") for r in rows) + 1
        body = " \\\\\n".join(rows)
        return ("%% CHECK table\n\\begin{center}\n\\begin{tabular}{%s}\n%s\n\\end{tabular}\n\\end{center}"
                % ("l" * ncol, body))
    if all(l.mathonly for l in lines):
        rows = [render_tokens(line_tokens(l), fnstore, l.page) for l in lines]
        rows = [r[1:-1] if r.startswith("$") and r.endswith("$") and r.count("$") == 2 else r for r in rows]
        if len(rows) == 1:
            return "\\[\n" + rows[0] + "\n\\]"
        return "\\begin{gather*}\n" + " \\\\\n".join(rows) + "\n\\end{gather*}"
    first = lines[0].text.strip()
    if first.startswith(("·", "•")):
        items = []
        for l in lines:
            ink = [c for c in l.chars if c.c.strip()]
            if ink and ink[0].c in "·•" and (not items or ink[0].x0 <= items[0][0].x0 + 3):
                l.chars = [c for c in l.chars if c is not ink[0]]
                l.bullet_x = ink[0].x0
                items.append([l])
            elif items:
                items[-1].append(l)
            else:
                items.append([l])
        out = ["\\begin{itemize}[label=$\\cdot$]"]
        for it in items:
            out.append("\\item " + render_tokens(join_line_tokens(it), fnstore, it[0].page))
        out.append("\\end{itemize}")
        return "\n".join(out)
    if ITEM_RE.match(first + " "):
        items = []
        cur = None
        for l in lines:
            t = l.text.strip()
            if ITEM_RE.match(t + " ") and (cur is None or l.x0 <= cur[0].x0 + 3):
                cur = [l]
                items.append(cur)
            else:
                cur.append(l)
        out = ["% CHECK list", "\\begin{examples}"]
        for it in items:
            s = render_tokens(join_line_tokens(it), fnstore, it[0].page)
            mm = re.match(r"^(\S+)\s+(.*)$", s, re.S)
            lab, rest = (mm.group(1), mm.group(2)) if mm else ("", s)
            out.append("\\item[%s] %s" % (lab, rest))
        out.append("\\end{examples}")
        return "\n".join(out)
    if all(abs((l.x0 + l.x1) / 2 - 305) < 14 and l.x0 > 135 for l in lines):
        rows = [render_tokens(line_tokens(l), fnstore, l.page) for l in lines]
        return "% CHECK centered\n\\begin{center}\n" + " \\\\\n".join(rows) + "\n\\end{center}"
    paras = []
    for b in subs:
        if all(l.mathonly for l in b):
            for l in b:
                r = render_tokens(line_tokens(l), fnstore, l.page)
                paras.append(r)
        else:
            paras.append(render_tokens(join_line_tokens(b), fnstore, b[0].page))
    return "% CHECK display\n\\begin{quote}\n" + "\n\n".join(paras) + "\n\\end{quote}"


SC_RE = re.compile(r"^(Definitions? of [^:]{1,80}:|Primitive vocabulary:)\s*")


def statement_of(bl, fnstore):
    """Definition (small caps label) or bold-label statement block."""
    raw = bl[0].text.strip().replace("ﬁ", "fi")
    lead_bf = [c for c in bl[0].chars if c.c.strip()][:3]
    if not (SC_RE.match(raw) or (lead_bf and all(c.kind == "bf" for c in lead_bf)
                                 and not raw.startswith("Exercise"))):
        return None
    t = render_tokens(join_line_tokens(bl), fnstore, bl[0].page)
    m = SC_RE.match(t)
    if m:
        return "\\begin{statement}{\\textsc{%s}}\n%s\n\\end{statement}" % (m.group(1), t[m.end():])
    m = re.match(r"^\\textbf\{([^{}]+)\}\s*", t)
    if m and not m.group(1).startswith("Exercise"):
        return "\\begin{statement}{\\textbf{%s}}\n%s\n\\end{statement}" % (m.group(1).strip(), t[m.end():])
    return None


def frame_boxes(rects):
    """Rectangles framed by pairs of vertical strokes (exercise boxes)."""
    vert = [r for r in rects if r.width < 1.5 and r.height > 20]
    out = []
    for a in vert:
        for b in vert:
            if b.x0 - a.x0 > 200 and abs(a.y0 - b.y0) < 2 and abs(a.y1 - b.y1) < 2:
                out.append(pymupdf.Rect(a.x0, a.y0, b.x1, a.y1))
    return out


def convert(first, last):
    doc = pymupdf.open(PDF)
    build_corpus(doc)
    pages = {}
    fnstore_list = []
    lastfn = None
    for pno in range(first, last + 1):
        lines, figs = page_lines(doc[pno - 1], pno)
        classify(lines, pno, False)
        body, fns = split_footnotes(lines)
        lastfn = parse_footnotes(fns, pno, fnstore_list, lastfn)
        drawings = [d["rect"] for d in doc[pno - 1].get_drawings()]
        pages[pno] = (body, figs, frame_boxes(drawings))
    fnstore = {}
    for key, flines in fnstore_list:
        fnstore[key] = render_tokens(join_line_tokens(flines))

    out = []
    para_open = False
    after_display = False
    in_ex = False

    def endpara():
        nonlocal para_open
        if para_open:
            out.append("")
        para_open = False

    for pno in range(first, last + 1):
        body, figs, drawings = pages[pno]
        out.append("%% p.%d" % pno)
        if figs:
            out.append("%% CHECK figure (xypic glyphs) on p.%d between y=%.0f and y=%.0f" % (pno, figs[0][0], figs[0][1]))
        # boxes (exercise frames, figure frames)
        boxes = drawings
        chap_title = []
        for i, ln in enumerate(body):
            if ln.role == "chap":
                if not ln.text.strip().startswith("Chapter"):
                    chap_title.append(ln)
        units = []
        for bl in blocks_of(body):
            disp = (bl[0].role == "body" and not prose_block(bl)
                    and not any(r.x0 - 2 <= bl[0].x0 and bl[0].x1 <= r.x1 + 2
                                and r.y0 <= bl[0].y <= r.y1 + 2 for r in boxes))
            if (disp and units and units[-1][0] and bl[0].y - units[-1][1][-1][-1].y <= 34):
                units[-1][1].append(bl)
            else:
                units.append((disp, [bl]))
        for disp, subs in units:
            bl = subs[0]
            l0 = bl[0]
            if in_ex and l0.role in ("chap", "sec", "subsec"):
                out.append("\\end{exercises}")
                out.append("")
                in_ex = False
            if l0.role == "chap":
                if l0.text.strip().startswith("Chapter"):
                    continue
                endpara()
                t = render_tokens(join_line_tokens(bl))
                t = re.sub(r"^\\textbf\{(.*)\}$", r"\1", t)
                out.append("\\chapter{%s}" % t)
                out.append("")
                continue
            if l0.role in ("sec", "subsec"):
                endpara()
                t = render_tokens(join_line_tokens(bl))
                t = re.sub(r"^\\textbf\{(.*)\}$", r"\1", t)
                t = t.replace("\\textbf{", "{")
                t = HEAD_RE.sub("", t)
                t = re.sub(r"^\{\s*\d+(\.\d+)*\s*\}\s*", "", t)
                cmd = "section" if l0.role == "sec" else "subsection"
                out.append("\\%s{%s}" % (cmd, t.strip()))
                out.append("")
                after_display = False
                continue
            inbox = any(r.x0 - 2 <= l0.x0 and l0.x1 <= r.x1 + 2 and r.y0 <= l0.y <= r.y1 + 2 for r in boxes)
            text0 = l0.text.strip()
            if inbox and text0.startswith("Exercise") and (l0.kinds["bf"] > 0):
                if not in_ex:
                    endpara()
                    out.append("\\begin{exercises}")
                    in_ex = True
                else:
                    out.append("")
                out.append(render_tokens(join_line_tokens(bl), fnstore, pno))
                para_open = False
                continue
            if in_ex:
                if inbox:
                    out.append(emit_display(bl, fnstore) if not text0.startswith(("a)", "b)", "c)", "d)", "e)", "f)", "g)", "h)", "i)", "j)")) else _ex_items(bl, fnstore))
                    continue
                out.append("\\end{exercises}")
                out.append("")
                in_ex = False
                after_display = True
            for l in bl:
                if getattr(l, "dropcap", False):
                    pass
            stmt = statement_of(bl, fnstore) if (not disp and is_body_left(l0.x0)) else None
            if stmt:
                out.append(stmt)
                para_open = True
                after_display = True
                continue
            if prose_block(bl):
                # paragraph segmentation by indent
                groups = []
                for j, l in enumerate(bl):
                    new = (is_indent(l.x0) and not getattr(l, "dropcap", False)
                           and not getattr(l, "afterdrop", False))
                    if j == 0 and not new and para_open:
                        groups.append(["cont", [l]])
                    elif new or not groups:
                        groups.append(["new" if new else ("cont" if after_display else "new"), [l]])
                    else:
                        groups[-1][1].append(l)
                for kind, ls in groups:
                    s = render_tokens(join_line_tokens(ls), fnstore, pno)
                    if kind == "new":
                        endpara()
                        out.append(s)
                    else:
                        if out and out[-1] and not out[-1].startswith("%"):
                            prev = out[-1]
                            if prev.endswith("-") and join_hyphen(prev, s):
                                out[-1] = prev[:-1] + s
                                para_open = True
                                continue
                        out.append(s)
                    para_open = True
                after_display = False
            else:
                out.append(emit_display(subs, fnstore))
                para_open = True
                after_display = True
    if in_ex:
        out.append("\\end{exercises}")
    for k, v in fnstore.items():
        out.append("%% CHECK unplaced footnote p.%d n.%d: %s" % (k[0], k[1], v))
    res = "\n".join(out) + "\n"
    res = res.replace("\\end{itemize}\n\\begin{itemize}[leftmargin=2.5em,itemsep=2pt]\n", "")
    return res


def _ex_items(bl, fnstore):
    items = []
    for l in bl:
        t = l.text.strip()
        if re.match(r"^[a-z]\)\**", t) and l.x0 > 150:
            items.append([l])
        elif items:
            items[-1].append(l)
        else:
            items.append([l])
    out = ["\\begin{itemize}[leftmargin=2.5em,itemsep=2pt]"]
    for it in items:
        s = render_tokens(join_line_tokens(it), fnstore, it[0].page)
        s = re.sub(r"^([a-z]\))\s*\\textbf\{(\*+)\}", r"\1\2", s)
        m = re.match(r"^([a-z]\)\**)\s*(.*)$", s, re.S)
        if m:
            out.append("\\item[%s] %s" % (m.group(1), m.group(2)))
        else:
            out.append("\\item[] " + s)
    out.append("\\end{itemize}")
    return "\n".join(out)


if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    sys.stdout.write(convert(a, b))
