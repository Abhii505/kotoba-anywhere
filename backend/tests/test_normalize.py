from app.services.normalize import is_latin, normalize, to_hiragana


def test_katakana_to_hiragana():
    assert to_hiragana("ネコ") == "ねこ"
    assert to_hiragana("ヴァイオリン") == "ゔぁいおりん"
    assert to_hiragana("日本語") == "日本語"


def test_normalize_nfkc_and_case():
    assert normalize("  ＡＢＣ  ") == "abc"
    assert normalize("ｶﾀｶﾅ") == "かたかな"
    assert normalize(None) == ""


def test_is_latin():
    assert is_latin("eat")
    assert is_latin("to eat")
    assert not is_latin("食べる")
    assert not is_latin("")
