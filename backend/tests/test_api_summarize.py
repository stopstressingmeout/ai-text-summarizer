import openai
import pytest
from pydantic import SecretStr

from app.config import settings
from tests.fakes import (
    GOOD_REPLY,
    make_connection_error,
    make_status_error,
)

VALID_TEXT = (
    "Remote work has changed how companies hire. Employers can now choose "
    "from candidates anywhere in the world, which widens the talent pool."
)


def body(**overrides):
    """A valid request body, with any fields you want to change."""
    payload = {"text": VALID_TEXT, "style": "tldr", "length": "short"}
    payload.update(overrides)
    return payload




def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["model"] == "gpt-4o-mini"
    assert data["api_key_loaded"] is True




def test_summarize_returns_content_and_usage(client, install_fake_ai):
    install_fake_ai(usage=(1200, 400))

    response = client.post("/summarize", json=body())

    assert response.status_code == 200
    data = response.json()
    assert data["result"] == GOOD_REPLY
    assert data["usage"]["prompt_tokens"] == 1200
    assert data["usage"]["completion_tokens"] == 400
    assert data["usage"]["total_tokens"] == 1600
    assert data["usage"]["cost_usd"] == pytest.approx(0.00042)


def test_summarize_asks_the_provider_correctly(client, install_fake_ai):
    fake = install_fake_ai()

    client.post("/summarize", json=body(style="tldr", length="short"))

    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call["model"] == "gpt-4o-mini"
    assert call["response_format"] == {"type": "json_object"}

    system_message, user_message = call["messages"]
    assert system_message["role"] == "system"
    assert "JSON" in system_message["content"]
    assert user_message["role"] == "user"
    assert VALID_TEXT in user_message["content"]
    assert "TL;DR" in user_message["content"]
    assert "about 40 words" in user_message["content"]


def test_style_and_length_have_defaults(client, install_fake_ai):
    fake = install_fake_ai()

    response = client.post("/summarize", json={"text": VALID_TEXT})

    assert response.status_code == 200
    user_prompt = fake.calls[0]["messages"][1]["content"]
    assert "bullet points" in user_prompt
    assert "about 100 words" in user_prompt



INVALID_BODIES = {
    "text too short": body(text="too short"),
    "text only spaces": body(text=" " * 80),
    "text too long": body(text="x" * 20_001),
    "unknown style": body(style="funny"),
    "unknown length": body(length="huge"),
    "missing text": {"style": "tldr", "length": "short"},
}


@pytest.mark.parametrize(
    "payload", INVALID_BODIES.values(), ids=INVALID_BODIES.keys()
)
def test_invalid_input_is_rejected_before_the_ai_is_called(
    client, install_fake_ai, payload
):
    fake = install_fake_ai()

    response = client.post("/summarize", json=payload)

    assert response.status_code == 422
    assert fake.calls == []




@pytest.mark.parametrize(
    ("error_class", "status", "expected"),
    [
        pytest.param(openai.AuthenticationError, 401, "rejected the API key", id="bad key"),
        pytest.param(openai.RateLimitError, 429, "rate limit", id="rate limit"),
        pytest.param(openai.NotFoundError, 404, "was not found", id="unknown model"),
        pytest.param(openai.BadRequestError, 400, "rejected the request", id="bad request"),
        pytest.param(openai.InternalServerError, 500, "returned an error", id="provider outage"),
    ],
)
def test_provider_errors_become_friendly_502s(
    client, install_fake_ai, error_class, status, expected
):
    install_fake_ai(error=make_status_error(error_class, status))

    response = client.post("/summarize", json=body())

    assert response.status_code == 502
    assert expected in response.json()["detail"]


def test_connection_failure_becomes_a_friendly_502(client, install_fake_ai):
    install_fake_ai(error=make_connection_error())

    response = client.post("/summarize", json=body())

    assert response.status_code == 502
    assert "Could not reach" in response.json()["detail"]


def test_provider_error_details_are_not_leaked_to_users(client, install_fake_ai):
    install_fake_ai(
        error=make_status_error(
            openai.InternalServerError, 500, "internal secret details"
        )
    )

    response = client.post("/summarize", json=body())

    assert "secret" not in response.text


def test_missing_api_key_gives_a_clear_502(client, monkeypatch):
    # No fake here: this exercises the real get_client() check.
    monkeypatch.setattr(settings, "openai_api_key", SecretStr(""))

    response = client.post("/summarize", json=body())

    assert response.status_code == 502
    assert "OPENAI_API_KEY is missing" in response.json()["detail"]




@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        pytest.param("this is not json", "expected JSON format", id="not json"),
        pytest.param('{"title": "Only a title"}', "expected JSON format", id="missing keys"),
        pytest.param(
            '{"title": "T", "summary": "S", "key_takeaways": "oops"}',
            "expected JSON format",
            id="wrong type",
        ),
        pytest.param("", "empty reply", id="empty reply"),
    ],
)
def test_malformed_ai_replies_become_friendly_502s(
    client, install_fake_ai, reply, expected
):
    install_fake_ai(reply=reply)

    response = client.post("/summarize", json=body())

    assert response.status_code == 502
    assert expected in response.json()["detail"]




def test_cors_allows_the_frontend(client):
    origin = "http://localhost:5173"

    response = client.options(
        "/summarize",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_unknown_websites(client):
    response = client.options(
        "/summarize",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers