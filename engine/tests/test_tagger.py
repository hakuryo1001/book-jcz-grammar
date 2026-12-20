"""Context rules for the particles the spacer already knows."""

from jczgrammar.models import Chunk
from jczgrammar.tagger import analyze, parse


def _rule(text: str, hanzi: str) -> str | None:
    for token in parse(text):
        if token.text == hanzi and token.rule_id:
            return token.rule_id
    return None


def test_perfective_is_bound_to_the_verb():
    tokens = parse("佢食咗飯。")
    zo = [token for token in tokens if token.rule_id == "ASP-zo"]
    assert len(zo) == 1
    assert zo[0].bound
    assert zo[0].convert
    assert zo[0].jyutping == "zo2"
    assert any(token.text == "食" and not token.convert for token in tokens)
    assert any(token.text == "飯" and token.category == "content" for token in tokens)


def test_pronoun_is_tagged_but_not_converted():
    tokens = parse("我食咗飯。")
    ngo = next(token for token in tokens if token.text == "我")
    assert ngo.category == "pronoun"
    assert ngo.convert is False


def test_topic_versus_demonstrative():
    assert _rule("邏輯呢，就係憑形式嚟保真。", "呢") == "NE-topic"
    assert _rule("呢本書", "呢") == "NE-dem"


def test_ge_uses():
    assert _rule("學生嘅書", "嘅") == "GE-poss-noun"
    assert _rule("我哋嘅定義", "嘅") == "GE-poss-pron"
    assert _rule("讀哲學嘅學生", "嘅") == "GE-rel"
    assert _rule("係咁嘅。", "嘅") == "GE-final"
    assert _rule("佢嘅話", "話") == "WAA-lex"
    gewaa = [token for token in parse("噉嘅話") if token.rule_id == "GEWAA-cond"]
    assert len(gewaa) == 2


def test_complementizer_after_zauhai():
    assert _rule("重點就係話蘋果可能唔跌。", "話") == "WAA-comp"


def test_comparative_versus_experiential():
    assert _rule("佢高過我。", "過") == "COMP-gwo"
    assert _rule("我食過飯。", "過") == "ASP-gwo"


def test_lexical_words_are_not_split():
    tokens = parse("要緊")
    assert [token.text for token in tokens] == ["要緊"]
    assert tokens[0].category == "content"
    tokens = parse("記得")
    assert [token.text for token in tokens] == ["記得"]


def test_negator_on_adjective_not_on_verb():
    clear = parse("唔清楚")
    assert any(token.rule_id == "NEG-m" and token.bound is False for token in clear)
    assert any(token.text == "清楚" and token.bound for token in clear)
    know = parse("唔知道")
    assert [token.text for token in know if token.category != "punct"] == ["唔", "知道"]
    assert know[0].bound is False and know[1].bound is False


def test_hand_built_topic_chunk():
    chunks = analyze([Chunk.of("邏輯"), Chunk.of("呢"), Chunk.of("，")])
    assert chunks[1].morphs[0].rule_id == "NE-topic"
    assert chunks[1].morphs[0].jyutping == "ne1"
