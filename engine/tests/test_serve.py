"""The page posts a payload; the default policy converts 咗 and leaves the words."""

from jczgrammar.serve import category_options, convert_payload, page_html, sample_text


def test_convert_payload_uses_the_default_policy():
    text = convert_payload({"text": "佢食咗飯。", "mode": "johab"})
    assert "飯" in text and "食" in text and "咗" not in text


def test_ruleset_payload_rewrites_the_pronoun():
    on = convert_payload({"text": "我哋食飯。", "mode": "johab"})
    off = convert_payload({"text": "我哋食飯。", "mode": "johab", "ruleset": False})
    assert "哋" not in on and on.startswith("我")
    assert "我哋" in off


def test_page_opens_with_the_sample_passage():
    sample = sample_text()
    html = page_html()
    assert sample.startswith("喺東亞漢字文化圈漫長嘅歷史入面")
    assert sample.rstrip().endswith("講出第一句冇辦法翻譯嘅真話嗰一刻。")
    assert "喺東亞漢字文化圈漫長嘅歷史入面" in html
    assert "Jyutcitzi mode" in html
    assert '<option value="johab" selected>composed</option>' in html
    assert html.count('name="cat" value=') == len(category_options())
    assert html.count(' checked>') >= len(category_options())
    assert 'id="ruleset" checked' in html
    assert "Canonical ruleset" in html
    assert "<select id=\"categories\">" not in html
    assert "\\jcz" not in html
