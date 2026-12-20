"""Word spacing stays stable on the sentences the segmenter is built for."""

from __future__ import annotations

from jczgrammar.segment import space_text


def test_wiki_sentences_keep_their_words():
    cases = {
        "佢哋喺屋企食咗飯。": "佢哋 喺 屋企 食咗 飯。",
        "唔知道": "唔 知道",
        "唔清楚": "唔清楚",
        "但係": "但係",
        "學生嘅書": "學生 嘅 書",
        "我哋嘅定義": "我哋嘅 定義",
        "係咁嘅。": "係 咁 嘅。",
        "寫出嚟": "寫出嚟",
        "一般嚟講": "一般嚟講",
        "具體嚟講": "具體嚟講",
        "佢嘅話": "佢嘅 話",
        "噉嘅話": "噉 嘅話",
    }
    for source, expected in cases.items():
        assert space_text(source) == expected, source


def test_math_and_index_are_left_alone():
    source = r"邏輯$P \wedge Q$後承\index{logical consequence}結束"
    spaced = space_text(source)
    assert r"$P \wedge Q$" in spaced
    assert r"\index{logical consequence}" in spaced
    assert "邏輯 " in spaced or spaced.startswith("邏輯")


def test_spacing_is_idempotent_on_its_own_output():
    text = "佢哋喺屋企食咗飯，但係唔清楚點解。"
    once = space_text(text)
    assert space_text(once) == once
