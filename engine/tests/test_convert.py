"""Particles change script. Nouns, verbs, and pronouns do not."""

from jczgrammar.convert import convert, encode_reading
from jczgrammar.lexicon import load_lexicon
from jczgrammar.policy import default_policy


def test_perfective_leaves_the_verb_and_the_noun():
    johab = convert("佢食咗飯。")
    linear = convert("佢食咗飯。", mode="johab_linear")
    assert "飯" in johab and "食" in johab and "咗" not in johab
    assert "飯" in linear and "食" in linear and "咗" not in linear
    assert johab != linear
    assert "佢" in johab


def test_segment_only_matches_spacing():
    assert convert("佢食咗飯。", segment_only=True) == "佢 食咗 飯。"


def test_latex_wraps_only_the_particle():
    wrapped = convert("食咗飯。", latex_wrap=True)
    assert wrapped.startswith("食\\jcz{")
    assert "飯" in wrapped
    assert "咗" not in wrapped


def test_ruleset_keeps_the_pronoun_and_encodes_dei():
    assert "我哋" in convert("我哋食飯。", ruleset=False)
    johab = convert("我哋食飯。")
    linear = convert("我哋食飯。", mode="johab_linear")
    assert johab.startswith("我" + encode_reading("dei6", "johab"))
    assert linear.startswith("我" + encode_reading("dei6", "johab_linear"))
    assert "哋" not in johab and "哋" not in linear
    assert johab != linear
    for word, head in (("你哋", "你"), ("佢哋", "佢"), ("人哋", "人")):
        out = convert(word + "食飯。")
        assert out.startswith(head + encode_reading("dei6", "johab"))
        assert "哋" not in out


def test_ruleset_still_converts_other_particles():
    text = convert("我哋食咗飯。")
    assert "哋" not in text
    assert "食" in text and "飯" in text and "咗" not in text


def test_policy_covers_real_categories():
    lexicon = load_lexicon()
    policy = default_policy()
    assert policy.convert <= set(lexicon.categories())
    for entry in lexicon.entries:
        assert entry.jyutping
        assert entry.rule_ids
        assert entry.gloss
        assert entry.my
        assert entry.category
