import json

import pytest

from app.llm.json_stream import SummaryExtractor


def extract(raw: str, chunk_size: int) -> str:
    """Feed the JSON in small pieces, like the AI does, and collect the summary text."""
    extractor = SummaryExtractor()
    collected = ""
    for start in range(0, len(raw), chunk_size):
        collected += extractor.feed(raw[start : start + chunk_size])
    return collected


PAYLOADS = {
    "plain": {
        "title": "T",
        "summary": "Hello world.",
        "key_takeaways": ["a", "b"],
    },
    "summary_key_first": {
        "summary": "Summary comes first.",
        "title": "T",
        "key_takeaways": ["a"],
    },
    "word_summary_appears_elsewhere": {
        "title": 'The "summary" of things',
        "summary": "Only this part counts.",
        "key_takeaways": ["summary: not this", "or this"],
    },
    "quotes_newlines_and_backslashes": {
        "title": "T",
        "summary": 'Line one\nLine "two" \\ done\t!',
        "key_takeaways": ["a"],
    },
    "accents_and_emoji": {
        "title": "T",
        "summary": "Café 😀 naïve",
        "key_takeaways": ["a"],
    },
    "bullet_list": {
        "title": "T",
        "summary": "- First point\n- Second point\n- Third point",
        "key_takeaways": ["a"],
    },
}


@pytest.mark.parametrize("name", PAYLOADS)
@pytest.mark.parametrize("ensure_ascii", [True, False])
@pytest.mark.parametrize("indent", [None, 2])
@pytest.mark.parametrize("chunk_size", [1, 2, 3, 7, 1000])
def test_extracts_the_whole_summary(name, ensure_ascii, indent, chunk_size):
    payload = PAYLOADS[name]
    raw = json.dumps(payload, ensure_ascii=ensure_ascii, indent=indent)

    assert extract(raw, chunk_size) == payload["summary"]


def test_returns_text_as_it_arrives():
    extractor = SummaryExtractor()

    assert extractor.feed('{"title": "T", "summ') == ""
    assert extractor.feed('ary": "Hel') == "Hel"
    assert extractor.feed("lo wor") == "lo wor"
    assert extractor.feed('ld", "key_takeaways": []}') == "ld"


def test_nothing_is_returned_when_there_is_no_summary():
    assert extract('{"title": "Only a title"}', 5) == ""


def test_title_text_never_leaks_into_the_summary():
    raw = json.dumps({"title": "SECRET TITLE", "summary": "Body.", "key_takeaways": []})

    assert "SECRET" not in extract(raw, 1)