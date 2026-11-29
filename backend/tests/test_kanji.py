from __future__ import annotations

import gzip

from sqlalchemy import select

from app.models import DictEntry, Kanji, KanjiComponent, WordKanji
from app.services.ingest_kanji import parse_kanjidic2, parse_kanjivg_svg

KANJIDIC2_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<kanjidic2>
  <character>
    <literal>\xe7\x8c\xab</literal>
    <misc>
      <grade>8</grade>
      <stroke_count>11</stroke_count>
      <freq>170</freq>
      <jlpt>2</jlpt>
    </misc>
    <query_code>
      <q_code qc_type="skip">1-3-8</q_code>
    </query_code>
    <reading_meaning>
      <rmgroup>
        <reading r_type="ja_on">\xe3\x83\x93\xe3\x83\xa7\xe3\x82\xa6</reading>
        <reading r_type="ja_kun">\xe3\x81\xad\xe3\x81\x93</reading>
        <reading r_type="nanori">\xe3\x81\xad</reading>
        <meaning>cat</meaning>
        <meaning>feline</meaning>
        <meaning m_lang="fr">chat</meaning>
      </rmgroup>
    </reading_meaning>
  </character>
</kanjidic2>
"""

KANJIVG_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:kvg="http://kanjivg.tagaini.net">
  <g kvg:element="\xe7\x8c\xab">
    <g kvg:element="\xe2\xba\xa8" kvg:radical="general" kvg:original="\xe7\x8a\xac"/>
    <g kvg:element="\xe8\x8b\x97"/>
    <g kvg:element="\xe7\x94\xb0"/>
  </g>
</svg>
"""


def test_parse_kanjidic2(tmp_path):
    path = tmp_path / "kanjidic2.xml.gz"
    with gzip.open(path, "wb") as handle:
        handle.write(KANJIDIC2_SAMPLE)

    rows = parse_kanjidic2(path)
    assert len(rows) == 1
    row = rows[0]
    assert row["literal"] == "猫"
    assert row["stroke_count"] == 11
    assert row["grade"] == 8
    assert row["frequency"] == 170
    assert row["jlpt"] == "2"
    assert row["skip"] == "1-3-8"
    assert row["meanings"] == ["cat", "feline"]
    assert row["on_readings"] == ["ビョウ"]
    assert row["kun_readings"] == ["ねこ"]
    assert row["nanori"] == ["ね"]


def test_parse_kanjivg_svg():
    components, radical = parse_kanjivg_svg(KANJIVG_SAMPLE, "猫")
    assert ("⺨", "radical") in components
    assert ("苗", "part") in components
    assert ("田", "part") in components
    assert ("犬", "original") in components
    assert radical == "⺨"


def test_parse_kanjivg_single_component_radical():
    data = (
        b'<svg xmlns="http://www.w3.org/2000/svg" '
        b'xmlns:kvg="http://kanjivg.tagaini.net">'
        b'<g kvg:element="\xe6\x97\xa5" kvg:radical="general"/></svg>'
    )
    components, radical = parse_kanjivg_svg(data, "日")
    assert components == []
    assert radical == "日"


def test_kanji_detail_words_and_svg(client, seeded, monkeypatch, tmp_path):
    from app.routers import kanji as kanji_router

    monkeypatch.setattr(kanji_router, "KANJIVG_DIR", tmp_path)
    (tmp_path / "猫.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")

    entry = seeded.execute(
        select(DictEntry).where(DictEntry.source_id == "1000010")
    ).scalar_one()
    seeded.add(
        Kanji(
            literal="猫",
            stroke_count=11,
            grade=8,
            jlpt="2",
            frequency=170,
            radical="⺨",
            skip="1-3-8",
            meanings=["cat"],
            on_readings=["ビョウ"],
            kun_readings=["ねこ"],
            nanori=[],
        )
    )
    seeded.flush()
    seeded.add(KanjiComponent(kanji="猫", component="⺨", kind="radical"))
    seeded.add(KanjiComponent(kanji="猫", component="苗", kind="part"))
    seeded.add(WordKanji(entry_id=entry.id, literal="猫", position=0))
    seeded.commit()

    detail = client.get("/api/kanji/猫")
    assert detail.status_code == 200
    body = detail.json()
    assert body["literal"] == "猫"
    assert body["stroke_count"] == 11
    assert body["radical"] == "⺨"
    assert body["meanings"] == ["cat"]
    assert body["has_svg"] is True
    assert {"component": "⺨", "kind": "radical"} in body["components"]

    words = client.get("/api/kanji/猫/words")
    assert words.status_code == 200
    assert [item["source_id"] for item in words.json()] == ["1000010"]

    svg = client.get("/api/kanji/猫/svg")
    assert svg.status_code == 200
    assert svg.headers["content-type"].startswith("image/svg+xml")


def test_kanji_missing_returns_404(client, seeded, monkeypatch, tmp_path):
    from app.routers import kanji as kanji_router

    monkeypatch.setattr(kanji_router, "KANJIVG_DIR", tmp_path)
    assert client.get("/api/kanji/犬").status_code == 404
    assert client.get("/api/kanji/犬/words").status_code == 404
    assert client.get("/api/kanji/犬/svg").status_code == 404
    assert client.get("/api/kanji/ab").status_code == 404
