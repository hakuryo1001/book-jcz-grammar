# jczgrammar

Segment spoken Cantonese, keep content words in Chinese characters, and write grammatical particles and verbal endings in Jyutcitzi.

The lexicon in `src/jczgrammar/data/lexicon/` is the list of function words. `data/policy.yaml` says which categories are converted. Nouns, verb stems, and adjectives are never converted. Inside a word such as 食咗, only 咗 changes.

`data/ruleset.yaml` is the canonical ruleset: a hand-edited list of whole-word overrides, on by default. `--no-ruleset` (and unticking Canonical ruleset on the page) skips it. A matching word is rendered from that file: `keep` stays in characters and `jyutping` is encoded in the active mode. 我哋, 你哋, 佢哋, and 人哋 keep the first character and write 哋 as `dei6`. Other words still follow the category policy.

```bash
uv sync --group dev
uv run jczg parse "佢哋喺屋企食咗飯。"
uv run jczg convert "佢哋喺屋企食咗飯。"
uv run jczg convert "佢哋喺屋企食咗飯。" --mode johab_linear
uv run jczg convert "佢哋喺屋企食咗飯。" --segment-only
uv run jczg convert "佢哋喺屋企食咗飯。" --no-ruleset
uv run jczg latex chapter.tex
uv run jczg serve
```

`jczg serve` opens http://127.0.0.1:8777. Cantonese goes in the left panel and Jyutcitzi appears on the right. The left panel starts filled with `data/sample.txt`. Grammatical components are written in Jyutcitzi by default, in composed form; linear is the other mode. Every category starts ticked. Canonical ruleset starts on. `--port` changes the port. Port 8765 is left for `jczbot review`.

`johab` (the default) is a composed square: the private-use letters of the syllable joined into one block (`jczspec.johab.to_johab`). `johab_linear` writes those letters in a row as ordinary characters.

`jczspec` is taken from the sibling checkout `jcz-grand-migration`. When this directory is copied out into its own repository, point `[tool.uv.sources] jczspec` at that repository instead of the relative path.

`tools/canto_space.py` in the book root spaces the `.tex` paths you pass it, using this package.
