import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import settings
from app.main import app
from tests.fakes import FakeClient


@pytest.fixture(autouse=True)
def stable_settings(monkeypatch):
    """Every test sees the same settings, whatever is in your real .env file."""
    monkeypatch.setattr(settings, "openai_model", "gpt-4o-mini")
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("sk-test-not-a-real-key"))


@pytest.fixture
def client():
    """A browser stand-in that calls our app directly."""
    return TestClient(app)


@pytest.fixture
def install_fake_ai(monkeypatch):
    """Swap the real AI connection for a fake one, and return the fake so tests can inspect it."""

    def install(**options):
        fake = FakeClient(**options)
        monkeypatch.setattr("app.llm.summarizer.get_client", lambda: fake)
        return fake

    return install