# Cantonese grammar and Jyutcitzi conversion

An English grammar of spoken Hong Kong Cantonese, arranged on the chapter plan of Matthews and Yip, and a Python engine that spaces Cantonese and writes grammatical particles in Jyutcitzi. Content words stay in Chinese characters.

The grammar is [`pristine/english/`](pristine/english/). [`pristine/cantonese/`](pristine/cantonese/) is the same kind of book skeleton, with the chapter files still empty. The converter lives in `engine/`.

The explanations and examples are original. Section numbers point at Matthews and Yip so a rule can be cited. The scan in `pristine/english/materials/` is local only and is not part of the git history.

## Engine

`jczspec` is read from the sibling checkout `jcz-grand-migration`.

```bash
cd engine
uv sync --group dev
uv run jczg parse "佢哋喺屋企食咗飯。"
uv run jczg convert "佢哋喺屋企食咗飯。"
uv run jczg convert "佢哋喺屋企食咗飯。" --mode johab_linear
uv run jczg serve
uv run pytest
```

`jczg serve` is a page at http://127.0.0.1:8777. Paste Cantonese, or convert the passage already in the box. `--port` changes the port.

`johab` (the default) is the composed block. `johab_linear` is the same letters in a row.

To space particular LaTeX files:

```bash
python3 tools/canto_space.py path/to/chapter.tex
```

## Book

Tables and examples are generated from the lexicon, then the grammar is compiled from its own directory:

```bash
uv run --project engine python tools/gen_tables.py
cd pristine/english
xelatex jcz-grammar.tex
```

The function-word lists are `engine/src/jczgrammar/data/lexicon/`. Which categories are converted is `engine/src/jczgrammar/data/policy.yaml`.
