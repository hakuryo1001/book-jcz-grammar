#!/usr/bin/env python3
"""Write the lexicon tables and example blocks the grammar book inputs.

    uv run --project engine python tools/gen_tables.py
"""

from __future__ import annotations

from pathlib import Path

import yaml

from jczgrammar.convert import convert
from jczgrammar.lexicon import load_lexicon

BOOK = Path(__file__).resolve().parents[1]
OUT = BOOK / "pristine" / "english" / "chapters-grammar" / "generated"
EXAMPLES = (
    Path(__file__).resolve().parents[1]
    / "engine"
    / "src"
    / "jczgrammar"
    / "data"
    / "examples.yaml"
)


def tex_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("#", "\\#")
        .replace("_", "\\_")
    )


def write_lexicon() -> None:
    grouped: dict[str, list] = {}
    for entry in load_lexicon().entries:
        grouped.setdefault(entry.category, []).append(entry)
    for category, entries in sorted(grouped.items()):
        lines = [
            f"% Generated from the {category} lexicon. Do not edit.",
            "\\begin{longtable}{@{}ll>{\\raggedright\\arraybackslash}p{4.5cm}l"
            ">{\\raggedright\\arraybackslash}p{3.5cm}@{}}",
            "\\toprule",
            "Form & Jyutping & Rule & Section & Gloss \\\\",
            "\\midrule",
            "\\endhead",
        ]
        for entry in entries:
            rules = ", ".join(f"\\engine{{{tex_escape(rule)}}}" for rule in entry.rule_ids)
            lines.append(
                f"{entry.hanzi} & {tex_escape(entry.reading)} & {rules} "
                f"& \\S{tex_escape(entry.my)} & {tex_escape(entry.gloss)} \\\\"
            )
        lines.append("\\bottomrule")
        lines.append("\\end{longtable}")
        lines.append("")
        (OUT / f"lex-{category}.tex").write_text("\n".join(lines), encoding="utf-8")


def write_examples() -> None:
    rows = yaml.safe_load(EXAMPLES.read_text(encoding="utf-8"))
    grouped: dict[str, list] = {}
    for row in rows:
        grouped.setdefault(row["chapter"], []).append(row)
    for chapter, items in grouped.items():
        lines = [f"% Generated examples for {chapter}. Do not edit."]
        for item in items:
            composed = convert(item["canto"], latex_wrap=True).rstrip("\n")
            linear = convert(item["canto"], mode="johab_linear").rstrip("\n")
            lines.extend(
                [
                    "\\begin{jczex}",
                    f"\\noindent {composed}\\\\",
                    f"{{\\small linear: {linear}}}\\\\",
                    f"\\textit{{{tex_escape(item['gloss'])}}} "
                    f"\\quad \\engine{{{tex_escape(item['rule'])}}}",
                    "\\end{jczex}",
                    "",
                ]
            )
        (OUT / f"ex-{chapter}.tex").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    write_lexicon()
    write_examples()
    print(f"wrote tables in {OUT}")


if __name__ == "__main__":
    main()
