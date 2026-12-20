"""Command line: parse, convert, or rewrite a LaTeX file."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .convert import MODES, convert
from .policy import policy_from_names
from .tagger import parse


def _text(value: str | None, path: str | None) -> str:
    if path:
        return Path(path).read_text(encoding="utf-8")
    if value:
        return value
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise SystemExit("provide text, --file, or stdin")


def _policy(names: str | None):
    if not names:
        return None
    return policy_from_names([part.strip() for part in names.split(",") if part.strip()])


def cmd_parse(args: argparse.Namespace) -> int:
    tokens = parse(_text(args.text, args.file), _policy(args.categories))
    print("bound\ttext\tcategory\trule\tconvert\tjyutping")
    for token in tokens:
        if token.category == "other" and not token.text.strip():
            continue
        print(
            f"{int(token.bound)}\t{token.text}\t{token.category}\t"
            f"{token.rule_id or ''}\t{int(token.convert)}\t{token.jyutping or ''}"
        )
    return 0


def cmd_convert(args: argparse.Namespace) -> int:
    sys.stdout.write(
        convert(
            _text(args.text, args.file),
            mode=args.mode,
            segment_only=args.segment_only,
            policy=_policy(args.categories),
            latex_wrap=args.latex,
            ruleset=args.ruleset,
        )
    )
    return 0


def cmd_latex(args: argparse.Namespace) -> int:
    paths = [Path(path) for path in args.paths]
    if not paths:
        raise SystemExit("give at least one .tex file")
    if len(paths) > 1 and not args.in_place:
        raise SystemExit("use --in-place when rewriting more than one file")
    for path in paths:
        rewritten = convert(
            path.read_text(encoding="utf-8"),
            mode=args.mode,
            segment_only=args.segment_only,
            policy=_policy(args.categories),
            latex_wrap=not args.raw,
            ruleset=args.ruleset,
        )
        if args.in_place:
            path.write_text(rewritten, encoding="utf-8")
            print(path, file=sys.stderr)
        else:
            sys.stdout.write(rewritten)
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .serve import DEFAULT_PORT, serve

    serve(port=args.port if args.port is not None else DEFAULT_PORT)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jczg")
    sub = parser.add_subparsers(dest="cmd", required=True)

    parse_cmd = sub.add_parser("parse", help="show the category of each word")
    parse_cmd.add_argument("text", nargs="?")
    parse_cmd.add_argument("--file")
    parse_cmd.add_argument("--categories", help="comma-separated categories to mark convertible")
    parse_cmd.set_defaults(func=cmd_parse)

    convert_cmd = sub.add_parser("convert", help="space words and convert particles")
    convert_cmd.add_argument("text", nargs="?")
    convert_cmd.add_argument("--file")
    convert_cmd.add_argument("--mode", default="johab", choices=MODES)
    convert_cmd.add_argument("--segment-only", action="store_true")
    convert_cmd.add_argument("--categories")
    convert_cmd.add_argument("--latex", action="store_true", help="wrap Jyutcitzi in \\jcz{}")
    convert_cmd.add_argument(
        "--ruleset",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="apply the canonical ruleset in data/ruleset.yaml (default). Use --no-ruleset to skip it",
    )
    convert_cmd.set_defaults(func=cmd_convert)

    latex_cmd = sub.add_parser("latex", help="rewrite Cantonese prose inside a .tex file")
    latex_cmd.add_argument("paths", nargs="*")
    latex_cmd.add_argument("--mode", default="johab", choices=MODES)
    latex_cmd.add_argument("--segment-only", action="store_true")
    latex_cmd.add_argument("--in-place", action="store_true")
    latex_cmd.add_argument("--categories")
    latex_cmd.add_argument("--raw", action="store_true", help="do not wrap Jyutcitzi in \\jcz{}")
    latex_cmd.add_argument(
        "--ruleset",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="apply the canonical ruleset (default). Use --no-ruleset to skip it",
    )
    latex_cmd.set_defaults(func=cmd_latex)

    serve_cmd = sub.add_parser("serve", help="open the local paste-and-convert page")
    serve_cmd.add_argument("--port", type=int, default=None)
    serve_cmd.set_defaults(func=cmd_serve)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
