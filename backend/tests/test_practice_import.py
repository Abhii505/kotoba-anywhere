"""Tests for the JTest4You practice-test parser."""

from __future__ import annotations

from app.services.ingest_jtest4you import parse_post


def _post(content: str) -> dict:
    return {
        "id": 123,
        "slug": "sample-test",
        "link": "https://example.test/sample-test/",
        "title": {"rendered": "JLPT N5 – Sample Exercise 7"},
        "categories": [2],
        "content": {"rendered": content},
    }


def test_parse_radio_question_and_answer_key():
    post = _post(
        """
        <p>1. これは _______ です。<br>
        <input name="quest1" type="radio" value="1"> ほん<br>
        <input name="quest1" type="radio" value="2"> つくえ<br>
        <input name="quest1" type="radio" value="3"> いす<br>
        <input name="quest1" type="radio" value="4"> かばん</p>
        <p><strong>Answer Key:</strong></p>
        <p>Question 1: 2 (これはつくえです。)</p>
        <p><strong>New words:</strong></p>
        <p>机 (tsukue): desk</p>
        """
    )

    data = parse_post(post)

    assert data["category"] == "grammar"
    assert data["sequence"] == 7
    assert data["question_count"] == 1
    question = data["blocks"][0]
    assert question["type"] == "question"
    assert question["number"] == 1
    assert question["answer"] == 2
    assert [option["text"] for option in question["options"]] == [
        "ほん",
        "つくえ",
        "いす",
        "かばん",
    ]
    assert data["new_words"] == ["机 (tsukue): desk"]


def test_parse_reading_without_radio_inputs():
    post = _post(
        """
        <p><strong>Reading Passage 1</strong></p>
        <p>わたしはがくせいです。</p>
        <p>「しつもん」これはなんですか。</p>
        <p>ほん<br>つくえ<br>いす<br>かばん</p>
        <p><strong>Answer Key:</strong></p>
        <p>Question 1: 1 (ほんです。)</p>
        """
    )
    post["categories"] = [24]
    post["title"] = {"rendered": "JLPT N5 – Reading Exercise 03"}

    data = parse_post(post)

    assert data["category"] == "reading"
    assert data["question_count"] == 1
    question = next(block for block in data["blocks"] if block["type"] == "question")
    assert question["prompt"] == "「しつもん」これはなんですか。"
    assert question["answer"] == 1
    assert question["options"][0]["text"] == "ほん"


def test_parse_listening_media_and_prompt():
    post = _post(
        """
        <figure><audio src="https://example.test/audio.mp3"></audio></figure>
        <p><strong>1. Question 1</strong></p>
        <figure><img src="https://example.test/image.gif" alt="diagram"></figure>
        <p><input name="quest1" type="radio" value="1"> 1<br>
        <input name="quest1" type="radio" value="2"> 2<br>
        <input name="quest1" type="radio" value="3"> 3<br>
        <input name="quest1" type="radio" value="4"> 4</p>
        <p>Answer key:</p>
        <p>Question 1: 4</p>
        """
    )
    post["categories"] = [5]
    post["title"] = {"rendered": "JLPT N5 – Listening Exercise 44"}

    data = parse_post(post)

    assert data["category"] == "listening"
    assert data["blocks"][0] == {
        "type": "audio",
        "src": "https://example.test/audio.mp3",
    }
    assert data["blocks"][1] == {"type": "text", "text": "1. Question 1"}
    assert data["blocks"][2] == {
        "type": "image",
        "src": "https://example.test/image.gif",
        "alt": "diagram",
    }
    question = data["blocks"][3]
    assert question["number"] == 1
    assert question["answer"] == 4
    assert question["prompt"] == ""
