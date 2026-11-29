from app.services.romaji import romaji_to_hiragana


def test_basic_romaji():
    assert romaji_to_hiragana("taberu") == "たべる"
    assert romaji_to_hiragana("neko") == "ねこ"
    assert romaji_to_hiragana("sushi") == "すし"
    assert romaji_to_hiragana("kanpai") == "かんぱい"


def test_digraphs_and_doubles():
    assert romaji_to_hiragana("kya") == "きゃ"
    assert romaji_to_hiragana("gakkou") == "がっこう"
    assert romaji_to_hiragana("matcha") == "まっちゃ"
    assert romaji_to_hiragana("konnichiwa") == "こんにちわ"


def test_english_words_are_rejected():
    assert romaji_to_hiragana("food") is None
    assert romaji_to_hiragana("cat") is None
    assert romaji_to_hiragana("to eat") is None
