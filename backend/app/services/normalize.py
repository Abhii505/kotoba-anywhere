"""Japanese text normalization shared by ingestion and search."""

from __future__ import annotations

import re
import unicodedata

_KATAKANA_START = 0x30A1
_KATAKANA_END = 0x30F6
_LATIN_RE = re.compile(r"^[A-Za-z0-9'\- ]+$")


def to_hiragana(text: str) -> str:
    out: list[str] = []
    for char in text:
        code = ord(char)
        if _KATAKANA_START <= code <= _KATAKANA_END:
            out.append(chr(code - 0x60))
        else:
            out.append(char)
    return "".join(out)


def normalize(text: str | None) -> str:
    if not text:
        return ""
    value = unicodedata.normalize("NFKC", text).strip()
    return to_hiragana(value).lower()


def is_latin(text: str) -> bool:
    return bool(text) and _LATIN_RE.match(text) is not None
