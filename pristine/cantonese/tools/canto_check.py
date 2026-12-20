#!/usr/bin/env python3
"""Compare a Cantonese chapter with its English source.

usage: python3 tools/canto_check.py chapters-cantonese/1.tex
"""
import re
import sys
import os

ROOT = os.path.join(os.path.dirname(__file__), "..")
GLOSS = os.path.join(ROOT, "translation", "glossary.tsv")

NAMES = set("Kripke Lewis Quine Godel Gödel Stalnaker Sider Russell Prior Priest Kleene "
            "Tarski Gettier Evans Geach Kaplan Marcus Lukasiewicz Boolos Hughes Cresswell "
            "Mendelson Gamut Lemmon Bencivenga Westerstahl Davies Humberstone Hilpinen "
            "Meyer Garrett Ed Boolean MP MT CP UG NEC PL PC MPL QML SQML SC VC EF "
            "Premise".split())
STRUCT = ("section", "subsection", "subsubsection", "footnote", "exercises", "tikzpicture")
# Written-Chinese particles that colloquial Cantonese prose should not lean on.
REGISTER = "的是不這那們個"
# '個' is also colloquial (一個), so only flag the others.
REGISTER = "的是不這那們"


def load_gloss():
    rows = []
    for line in open(GLOSS, encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 2 or p[0] == "english" or len(p[0]) < 4:
            continue
        rows.append((p[0], p[1]))
    rows.sort(key=lambda r: -len(r[0]))
    return rows


def strip_math(s):
    s = re.sub(r"\\\[.*?\\\]", " ", s, flags=re.S)
    s = re.sub(r"\$.*?\$", " ", s)
    s = re.sub(r"%.*", "", s)
    return s


def counts(text):
    return {k: len(re.findall(r"\\%s\b|\\begin\{%s\}" % (k, k), text)) for k in STRUCT}


def english_source(fn):
    base = os.path.basename(fn)
    return os.path.join(ROOT, "chapters-english", base)


def main(argv):
    gloss = load_gloss()
    bad = 0
    for fn in argv:
        text = open(fn, encoding="utf-8").read()
        en_path = english_source(fn)
        en = open(en_path, encoding="utf-8").read() if os.path.exists(en_path) else ""
        prose = strip_math(text)
        # leftover Latin words outside （english） glosses and proper names
        bare = re.sub(r"（[A-Za-z][^）]*）", " ", prose)
        words = re.findall(r"\b[A-Za-z][A-Za-z’']{2,}\b", bare)
        left = sorted({w for w in words if w not in NAMES and not w.isupper()})
        print(fn)
        if left:
            bad += 1
            print("  leftover English:", ", ".join(left[:25]), ("…" if len(left) > 25 else ""))
        if en:
            ce, cc = counts(en), counts(text)
            for k in STRUCT:
                if ce[k] != cc[k]:
                    bad += 1
                    print("  structure %s: english %d, cantonese %d" % (k, ce[k], cc[k]))
            en_prose = strip_math(en).lower()
            for eng, can in gloss:
                if eng.lower() in en_prose and can and can not in text:
                    # only report the longer, specific terms
                    if " " in eng or len(eng) > 12:
                        bad += 1
                        print("  missing term:", eng, "->", can)
                        break
        reg = [ch for ch in REGISTER if prose.count(ch) > 8]
        if reg:
            print("  register check (frequent):", " ".join("%s×%d" % (c, prose.count(c)) for c in reg))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
