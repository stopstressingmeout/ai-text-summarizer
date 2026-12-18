from pathlib import Path

from pydantic import SecretStr

from app.config import Settings, settings

ROUTES_FILE = Path(__file__).resolve().parent.parent / "app" / "api" / "routes.py"


def test_routes_contain_no_ai_code():
    """The architecture rule: no provider calls or prompt text inside the web routes."""
    source = ROUTES_FILE.read_text(encoding="utf-8").lower()

    for forbidden in (
        "openai",
        "llm.client",
        "llm.prompts",
        "llm.pricing",
        "you are a",
    ):
        assert forbidden not in source, f"routes.py must not contain '{forbidden}'"


def test_api_key_is_hidden_when_settings_are_printed(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("sk-super-secret-123"))

    assert "sk-super-secret-123" not in repr(settings)
    assert "sk-super-secret-123" not in str(settings)


def test_api_key_is_set_detection():
    assert Settings(openai_api_key="sk-a-real-looking-key").api_key_is_set is True
    assert Settings(openai_api_key="").api_key_is_set is False
    assert Settings(openai_api_key="your-api-key-here").api_key_is_set is False