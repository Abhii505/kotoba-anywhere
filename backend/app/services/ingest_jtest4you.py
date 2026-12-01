"""Import JLPT N5 practice tests from JTest4You's WordPress API."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from lxml import html as lxml_html
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import PracticeTest

BASE_URL = "https://japanesetest4you.com"
API_URL = f"{BASE_URL}/wp-json/wp/v2"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
CATEGORIES = {
    2: "grammar",
    3: "vocabulary",
    4: "kanji",
    5: "listening",
    24: "reading",
}
CATEGORY_IDS = tuple(CATEGORIES)
_BR_RE = re.compile(r"<br\s*/?>", re.I)
_SPACE_RE = re.compile(r"[ \t\f\v]+")
_ANSWER_RE = re.compile(r"Question\s*(\d+)\s*:\s*([1-4])")
_RADIO_RE = re.compile(r"quest(\d+)")


def _normalize_text(value: str) -> str:
    lines: list[str] = []
    for line in value.replace("\r", "").split("\n"):
        cleaned = _SPACE_RE.sub(" ", line).strip()
        if cleaned:
            lines.append(cleaned)
    return "\n".join(lines)


def _text(element: Any) -> str:
    return _normalize_text("".join(element.itertext()))


def _title_text(value: str) -> str:
    try:
        return _text(lxml_html.fromstring(f"<div>{value}</div>"))
    except (ValueError, TypeError):
        return _normalize_text(value)


def _parse_answers(text: str) -> tuple[dict[int, int], dict[int, str]]:
    answers: dict[int, int] = {}
    explanations: dict[int, str] = {}
    for line in text.splitlines():
        match = _ANSWER_RE.search(line)
        if match:
            number = int(match.group(1))
            answers[number] = int(match.group(2))
            explanations[number] = line.strip()
    return answers, explanations


def _split_content(rendered: str) -> tuple[list[Any], dict[int, int], dict[int, str], list[str]]:
    root = lxml_html.fromstring(_BR_RE.sub("\n", rendered))
    children = list(root)

    stop: int | None = None
    for index, element in enumerate(children):
        if _text(element).lower().startswith("answer key"):
            stop = index
            break

    main = children[:stop] if stop is not None else children
    tail = children[stop:] if stop is not None else []
    answers, explanations = _parse_answers("\n".join(_text(element) for element in tail))

    new_words: list[str] = []
    collecting = False
    for element in tail:
        text = _text(element)
        if text.lower().startswith("new words"):
            collecting = True
            continue
        if collecting and text:
            new_words.extend(text.splitlines())

    return main, answers, explanations, new_words


def _option_text(input_element: Any) -> str:
    tail = _normalize_text(input_element.tail or "")
    if tail:
        return tail.splitlines()[0]
    next_element = input_element.getnext()
    if next_element is not None:
        return _text(next_element).splitlines()[0] if _text(next_element) else ""
    return ""


def _parse_radio_questions(main: list[Any]) -> dict[int, dict[str, Any]]:
    groups: dict[int, list[Any]] = {}
    for element in main:
        for input_element in element.xpath('.//input[@type="radio"]'):
            match = _RADIO_RE.fullmatch(input_element.get("name", ""))
            if match:
                groups.setdefault(int(match.group(1)), []).append(input_element)

    questions: dict[int, dict[str, Any]] = {}
    for number, inputs in groups.items():
        parent = inputs[0].getparent()
        prompt = _normalize_text(parent.text or "")
        if not prompt:
            parts: list[str] = []
            for child in parent.iterchildren():
                if child is inputs[0]:
                    break
                parts.append(_text(child))
                if child.tail:
                    parts.append(child.tail)
            prompt = _normalize_text(" ".join(parts))

        options = [_option_text(input_element) for input_element in inputs]
        questions[number] = {
            "type": "question",
            "number": number,
            "prompt": prompt,
            "options": [
                {"value": index, "text": text}
                for index, text in enumerate(options, start=1)
            ],
        }
    return questions


def _is_question_prompt(text: str) -> bool:
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) > 2:
        return False
    stripped = text.strip()
    return (
        "しつもん" in stripped
        or "には、なにをいれますか" in stripped
        or stripped.endswith("か。")
    )


def _fallback_questions(
    blocks: list[dict[str, Any]],
    answers: dict[int, int],
    explanations: dict[int, str],
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    pending_prompt: str | None = None
    number = 1

    for block in blocks:
        if block["type"] != "text":
            result.append(block)
            continue

        lines = [line for line in block["text"].splitlines() if line.strip()]
        if pending_prompt is not None and len(lines) == 4:
            result.append(
                _question_block(
                    number, pending_prompt, lines, answers, explanations
                )
            )
            number += 1
            pending_prompt = None
            continue

        if len(lines) >= 5 and _is_question_prompt(lines[0]) and len(lines[1:5]) == 4:
            result.append(
                _question_block(number, lines[0], lines[1:5], answers, explanations)
            )
            number += 1
            pending_prompt = None
            continue

        if _is_question_prompt(block["text"]):
            pending_prompt = block["text"]
            continue

        result.append(block)

    return result


def _question_block(
    number: int,
    prompt: str,
    options: list[str],
    answers: dict[int, int],
    explanations: dict[int, str],
) -> dict[str, Any]:
    return {
        "type": "question",
        "number": number,
        "prompt": _normalize_text(prompt),
        "options": [
            {"value": index, "text": _normalize_text(text)}
            for index, text in enumerate(options, start=1)
        ],
        "answer": answers.get(number, 0),
        "explanation": explanations.get(number, ""),
    }


def _build_blocks(
    main: list[Any],
    answers: dict[int, int],
    explanations: dict[int, str],
) -> list[dict[str, Any]]:
    questions = _parse_radio_questions(main)
    for number, question in questions.items():
        question["answer"] = answers.get(number, 0)
        question["explanation"] = explanations.get(number, "")

    blocks: list[dict[str, Any]] = []
    seen: set[int] = set()
    for element in main:
        inputs = element.xpath('.//input[@type="radio"]')
        numbers: list[int] = []
        for input_element in inputs:
            match = _RADIO_RE.fullmatch(input_element.get("name", ""))
            if match:
                numbers.append(int(match.group(1)))

        if numbers:
            for number in sorted(set(numbers)):
                if number in seen:
                    continue
                question = questions.get(number)
                if question is None:
                    question = _question_block(
                        number, "", [], answers, explanations
                    )
                blocks.append(question)
                seen.add(number)
            continue

        audios = element.xpath(".//audio[@src]")
        if audios:
            for audio in audios:
                blocks.append({"type": "audio", "src": audio.get("src")})
            continue

        images = element.xpath(".//img[@src]")
        if images:
            for image in images:
                blocks.append(
                    {
                        "type": "image",
                        "src": image.get("src"),
                        "alt": image.get("alt") or "",
                    }
                )
            continue

        text = _text(element)
        if text:
            blocks.append({"type": "text", "text": text})

    if not any(block["type"] == "question" for block in blocks) and answers:
        blocks = _fallback_questions(blocks, answers, explanations)

    return blocks


def parse_post(post: dict[str, Any]) -> dict[str, Any]:
    category_ids = [int(value) for value in post.get("categories", [])]
    category = next(
        (CATEGORIES[value] for value in category_ids if value in CATEGORIES), ""
    )
    if not category:
        raise ValueError(f"Unsupported category: {category_ids}")

    title = _title_text(post["title"]["rendered"])
    sequence_match = re.search(r"(\d+)\s*$", title)
    sequence = int(sequence_match.group(1)) if sequence_match else 0

    main, answers, explanations, new_words = _split_content(
        post["content"]["rendered"]
    )
    blocks = _build_blocks(main, answers, explanations)
    questions = [block for block in blocks if block["type"] == "question"]

    if not questions:
        raise ValueError(f"No questions parsed for {post.get('slug')}")
    if len(questions) != len(answers):
        raise ValueError(
            f"Question/answer mismatch for {post.get('slug')}: "
            f"{len(questions)} questions, {len(answers)} answers"
        )
    for question in questions:
        if len(question["options"]) != 4 or not all(
            option["text"] for option in question["options"]
        ):
            raise ValueError(
                f"Invalid options for {post.get('slug')} question {question['number']}"
            )
        if question["answer"] not in (1, 2, 3, 4):
            raise ValueError(
                f"Missing answer for {post.get('slug')} question {question['number']}"
            )

    return {
        "source": "jtest4you",
        "source_id": str(post["id"]),
        "level": "N5",
        "category": category,
        "title": title,
        "slug": str(post["slug"]),
        "url": str(post["link"]),
        "sequence": sequence,
        "question_count": len(questions),
        "blocks": blocks,
        "new_words": new_words,
    }


def _get_json(url: str) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_n5_posts(
    *, limit: int | None = None, api_url: str = API_URL
) -> list[dict[str, Any]]:
    posts: list[dict[str, Any]] = []
    page = 1
    while True:
        params = urllib.parse.urlencode(
            {
                "categories": ",".join(str(value) for value in CATEGORY_IDS),
                "per_page": 100,
                "page": page,
                "orderby": "date",
                "order": "asc",
                "_fields": "id,slug,link,title,content,categories,date,modified",
            }
        )
        try:
            data = _get_json(f"{api_url}/posts?{params}")
        except urllib.error.HTTPError as exc:
            if exc.code == 400:
                break
            raise
        if not data:
            break
        posts.extend(data)
        if len(data) < 100:
            break
        page += 1

    return posts[:limit] if limit else posts


def import_n5(
    session: Session,
    *,
    limit: int | None = None,
    api_url: str = API_URL,
) -> dict[str, Any]:
    created = 0
    updated = 0
    skipped = 0
    errors: list[str] = []

    posts = fetch_n5_posts(limit=limit, api_url=api_url)

    for post in posts:
        try:
            data = parse_post(post)
        except Exception as exc:  # noqa: BLE001
            skipped += 1
            errors.append(f"{post.get('slug')}: {exc}")
            continue

        existing = session.execute(
            select(PracticeTest).where(
                PracticeTest.source == data["source"],
                PracticeTest.source_id == data["source_id"],
            )
        ).scalar_one_or_none()

        if existing is None:
            session.add(PracticeTest(**data))
            created += 1
        else:
            for key, value in data.items():
                setattr(existing, key, value)
            updated += 1

    session.commit()
    return {
        "fetched": len(posts),
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "errors": errors,
    }
