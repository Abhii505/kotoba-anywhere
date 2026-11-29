"""Best-effort Hepburn/Kunrei romaji -> hiragana conversion for search."""

from __future__ import annotations

import re

_SYLLABLES = {
    # vowels
    "a": "あ", "i": "い", "u": "う", "e": "え", "o": "お",
    # k
    "ka": "か", "ki": "き", "ku": "く", "ke": "け", "ko": "こ",
    "kya": "きゃ", "kyu": "きゅ", "kyo": "きょ",
    # g
    "ga": "が", "gi": "ぎ", "gu": "ぐ", "ge": "げ", "go": "ご",
    "gya": "ぎゃ", "gyu": "ぎゅ", "gyo": "ぎょ",
    # s
    "sa": "さ", "si": "し", "shi": "し", "su": "す", "se": "せ", "so": "そ",
    "sha": "しゃ", "shu": "しゅ", "sho": "しょ",
    "sya": "しゃ", "syu": "しゅ", "syo": "しょ",
    # z / j
    "za": "ざ", "zi": "じ", "ji": "じ", "zu": "ず", "ze": "ぜ", "zo": "ぞ",
    "ja": "じゃ", "ju": "じゅ", "jo": "じょ",
    "jya": "じゃ", "jyu": "じゅ", "jyo": "じょ",
    "zya": "じゃ", "zyu": "じゅ", "zyo": "じょ",
    # t
    "ta": "た", "ti": "ち", "chi": "ち", "tu": "つ", "tsu": "つ", "te": "て", "to": "と",
    "cha": "ちゃ", "chu": "ちゅ", "cho": "ちょ",
    "tya": "ちゃ", "tyu": "ちゅ", "tyo": "ちょ",
    "cya": "ちゃ", "cyu": "ちゅ", "cyo": "ちょ",
    "tsa": "つぁ", "tsi": "つぃ", "tse": "つぇ", "tso": "つぉ",
    # d
    "da": "だ", "di": "ぢ", "du": "づ", "de": "で", "do": "ど",
    "dya": "ぢゃ", "dyu": "ぢゅ", "dyo": "ぢょ",
    # n
    "na": "な", "ni": "に", "nu": "ぬ", "ne": "ね", "no": "の",
    "nya": "にゃ", "nyu": "にゅ", "nyo": "にょ",
    # h
    "ha": "は", "hi": "ひ", "hu": "ふ", "fu": "ふ", "he": "へ", "ho": "ほ",
    "hya": "ひゃ", "hyu": "ひゅ", "hyo": "ひょ",
    # b
    "ba": "ば", "bi": "び", "bu": "ぶ", "be": "べ", "bo": "ぼ",
    "bya": "びゃ", "byu": "びゅ", "byo": "びょ",
    # p
    "pa": "ぱ", "pi": "ぴ", "pu": "ぷ", "pe": "ぺ", "po": "ぽ",
    "pya": "ぴゃ", "pyu": "ぴゅ", "pyo": "ぴょ",
    # m
    "ma": "ま", "mi": "み", "mu": "む", "me": "め", "mo": "も",
    "mya": "みゃ", "myu": "みゅ", "myo": "みょ",
    # y
    "ya": "や", "yu": "ゆ", "yo": "よ", "ye": "いぇ",
    # r
    "ra": "ら", "ri": "り", "ru": "る", "re": "れ", "ro": "ろ",
    "rya": "りゃ", "ryu": "りゅ", "ryo": "りょ",
    # w
    "wa": "わ", "wi": "うぃ", "we": "うぇ", "wo": "を",
    # v
    "va": "ゔぁ", "vi": "ゔぃ", "vu": "ゔ", "ve": "ゔぇ", "vo": "ゔぉ",
    # f
    "fa": "ふぁ", "fi": "ふぃ", "fe": "ふぇ", "fo": "ふぉ",
    # small kana
    "xa": "ぁ", "xi": "ぃ", "xu": "ぅ", "xe": "ぇ", "xo": "ぉ",
    "la": "ぁ", "li": "ぃ", "lu": "ぅ", "le": "ぇ", "lo": "ぉ",
    "xya": "ゃ", "xyu": "ゅ", "xyo": "ょ",
    "lya": "ゃ", "lyu": "ゅ", "lyo": "ょ",
    "xtsu": "っ", "ltsu": "っ",
    # common loanword combos
    "she": "しぇ", "che": "ちぇ", "je": "じぇ",
}

_MAX_SYLLABLE = max(len(key) for key in _SYLLABLES)
_ROMAN_RE = re.compile(r"^[a-z'\- ]+$")
_DOUBLING = set("kstpcdgbhjrfyvz")


def romaji_to_hiragana(text: str) -> str | None:
    value = text.strip().lower().replace(" ", "")
    if len(value) < 2 or not _ROMAN_RE.match(value):
        return None

    out: list[str] = []
    index = 0
    while index < len(value):
        char = value[index]

        matched = False
        for length in range(min(_MAX_SYLLABLE, len(value) - index), 0, -1):
            chunk = value[index : index + length]
            if chunk in _SYLLABLES:
                out.append(_SYLLABLES[chunk])
                index += length
                matched = True
                break
        if matched:
            continue

        if char == "-":
            out.append("ー")
            index += 1
            continue

        if char == "n":
            following = value[index + 1] if index + 1 < len(value) else ""
            if following == "'":
                out.append("ん")
                index += 2
                continue
            if following == "n":
                out.append("ん")
                index += 1
                continue
            if not following or following not in "aeiouy":
                out.append("ん")
                index += 1
                continue

        if char == "m" and index + 1 < len(value) and value[index + 1] in "bpm":
            out.append("ん")
            index += 1
            continue

        if value.startswith("tch", index):
            out.append("っ")
            index += 1
            continue

        if (
            index + 1 < len(value)
            and char == value[index + 1]
            and char in _DOUBLING
        ):
            out.append("っ")
            index += 1
            continue

        return None

    return "".join(out)
