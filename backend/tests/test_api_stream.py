import json

import openai
from pydantic import SecretStr

from app.config import settings
from tests.fakes import GOOD_REPLY, make_status_error, parse_sse

VALID_TEXT = (
    "Remote work has changed how companies hire. Employers can now choose "
    "from candidates anywhere in the world, which widens the talent pool."
)


def body(**overrides):
    payload = {"text": VALID_TEXT, "style": "tldr", "length": "short"}
    payload.update(overrides)
    return payload


def delta_text(events):
    """All the summary text from the 'delta' events, joined together."""
    return "".join(e["text"] for e in events if e["type"] == "delta")


def test_stream_sends_deltas_then_a_done_event(client, install_fake_ai):
    install_fake_ai(usage=(1200, 400))

    response = client.post("/stream", json=body())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_sse(response.text)
    types = [e["type"] for e in events]

    assert types[-1] == "done"
    assert types.count("done") == 1
    assert "delta" in types
    assert "error" not in types

    assert delta_text(events) == GOOD_REPLY["summary"]

    done = events[-1]
    assert done["result"] == GOOD_REPLY
    assert done["usage"]["total_tokens"] == 1600
    assert done["usage"]["cost_usd"] == 0.00042


def test_stream_works_even_when_pieces_are_one_character(client, install_fake_ai):
    one_char_pieces = list(json.dumps(GOOD_REPLY))
    install_fake_ai(stream_pieces=one_char_pieces)

    events = parse_sse(client.post("/stream", json=body()).text)

    assert delta_text(events) == GOOD_REPLY["summary"]
    assert events[-1]["type"] == "done"


def test_stream_asks_the_provider_for_a_stream_with_usage(client, install_fake_ai):
    fake = install_fake_ai()

    client.post("/stream", json=body())

    call = fake.calls[0]
    assert call["stream"] is True
    assert call["stream_options"] == {"include_usage": True}
    assert call["response_format"] == {"type": "json_object"}


def test_stream_estimates_tokens_when_the_provider_sends_none(client, install_fake_ai):
    install_fake_ai(include_stream_usage=False)

    events = parse_sse(client.post("/stream", json=body()).text)

    usage = events[-1]["usage"]
    assert events[-1]["type"] == "done"
    assert usage["prompt_tokens"] > 0
    assert usage["completion_tokens"] > 0
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]


def test_invalid_input_is_rejected_before_streaming_starts(client, install_fake_ai):
    fake = install_fake_ai()

    response = client.post("/stream", json=body(text="too short"))

    assert response.status_code == 422
    assert fake.calls == []


def test_provider_error_arrives_as_an_error_event(client, install_fake_ai):
    install_fake_ai(error=make_status_error(openai.AuthenticationError, 401))

    response = client.post("/stream", json=body())

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert len(events) == 1
    assert events[0]["type"] == "error"
    assert "rejected the API key" in events[0]["message"]


def test_invalid_ai_reply_ends_with_an_error_event(client, install_fake_ai):
    install_fake_ai(stream_pieces=["this is ", "not json"])

    events = parse_sse(client.post("/stream", json=body()).text)

    types = [e["type"] for e in events]
    assert types[-1] == "error"
    assert "done" not in types
    assert "expected JSON format" in events[-1]["message"]


def test_missing_api_key_arrives_as_an_error_event(client, monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", SecretStr(""))

    events = parse_sse(client.post("/stream", json=body()).text)

    assert events[-1]["type"] == "error"
    assert "OPENAI_API_KEY is missing" in events[-1]["message"]


def test_unexpected_crash_is_hidden_behind_a_generic_message(client, install_fake_ai):
    install_fake_ai(error=RuntimeError("secret internal detail"))

    response = client.post("/stream", json=body())

    events = parse_sse(response.text)
    assert events[-1]["type"] == "error"
    assert events[-1]["message"] == "Something went wrong. Please try again."
    assert "secret" not in response.text