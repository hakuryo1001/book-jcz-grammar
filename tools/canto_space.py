#!/usr/bin/env python3
"""Insert spaces between Cantonese words in the LaTeX files you name.

The rules live in the jczgrammar engine.

    python3 tools/canto_space.py path/to/chapter.tex
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine" / "src"))

from jczgrammar.segment import space_paths  # noqa: E402


def main(argv: list[str]) -> None:
    if not argv:
        raise SystemExit("give one or more .tex paths")
    space_paths([Path(path) for path in argv])


if __name__ == "__main__":
    main(sys.argv[1:])
