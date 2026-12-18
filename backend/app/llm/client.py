from openai import AsyncOpenAI

from app.config import settings

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    """Return the shared AI client, creating it on first use."""
    global _client

    if not settings.api_key_is_set:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Add your real key to backend/.env and restart."
        )

    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            base_url=settings.openai_base_url or None,
        )

    return _client