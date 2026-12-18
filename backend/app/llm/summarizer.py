import logging
from collections.abc import AsyncIterator
from typing import Any

import openai
from openai import AsyncOpenAI
from pydantic import ValidationError

from app.config import settings
from app.llm.client import get_client
from app.llm.json_stream import SummaryExtractor
from app.llm.pricing import build_usage
from app.llm.prompts import build_messages
from app.schemas.summary import SummarizeRequest, SummarizeResponse, SummaryContent

logger = logging.getLogger(__name__)


class SummarizerError(Exception):
    """Raised when summarizing fails. The message is safe to show to users."""


def _get_client() -> AsyncOpenAI:
    """Get the AI client, turning a missing-key problem into a SummarizerError."""
    try:
        return get_client()
    except RuntimeError as e:
        raise SummarizerError(str(e)) from e


def _translate_error(e: openai.APIError) -> SummarizerError:
    """Turn the library's technical errors into one friendly SummarizerError."""
    if isinstance(e, openai.AuthenticationError):
        return SummarizerError(
            "The AI provider rejected the API key. Check OPENAI_API_KEY in .env."
        )
    if isinstance(e, openai.RateLimitError):
        return SummarizerError(
            "The AI provider says the rate limit was hit or credits ran out."
        )
    if isinstance(e, openai.NotFoundError):
        return SummarizerError(
            f"The model '{settings.openai_model}' was not found. "
            "Check OPENAI_MODEL and OPENAI_BASE_URL in .env."
        )
    if isinstance(e, openai.BadRequestError):
        logger.error("Provider rejected the request: %s", e)
        return SummarizerError(
            "The AI provider rejected the request. The model may not support this option."
        )
    if isinstance(e, openai.APIConnectionError):
        return SummarizerError("Could not reach the AI provider. Check your internet.")

    # Log the real details for you, but keep the user-facing message generic.
    logger.error("Unexpected provider error: %s", e)
    return SummarizerError("The AI provider returned an error. Please try again.")


def _parse_content(raw_reply: str | None) -> SummaryContent:
    """Check the AI's JSON reply against our strict schema."""
    if not raw_reply or not raw_reply.strip():
        raise SummarizerError("The AI returned an empty reply. Please try again.")
    try:
        return SummaryContent.model_validate_json(raw_reply)
    except ValidationError as e:
        raise SummarizerError(
            "The AI reply did not match the expected JSON format. Please try again."
        ) from e


async def summarize(request: SummarizeRequest) -> SummarizeResponse:
    """Summarize the text and return structured content plus token usage and cost."""
    client = _get_client()
    messages = build_messages(request.text, request.style, request.length)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.3,
        )
    except openai.APIError as e:
        raise _translate_error(e) from e

    content = _parse_content(response.choices[0].message.content)

    usage = response.usage
    prompt_tokens = usage.prompt_tokens if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0

    return SummarizeResponse(
        result=content,
        usage=build_usage(settings.openai_model, prompt_tokens, completion_tokens),
    )


async def summarize_stream(request: SummarizeRequest) -> AsyncIterator[dict[str, Any]]:
    """Summarize the text, yielding events as the summary is written.

    Events:
      {"type": "delta", "text": "..."}   a new piece of summary text
      {"type": "done", "result": {...}, "usage": {...}}   the final validated result
    """
    client = _get_client()
    messages = build_messages(request.text, request.style, request.length)

    extractor = SummaryExtractor()
    raw_parts: list[str] = []
    prompt_tokens: int | None = None
    completion_tokens: int | None = None

    try:
        stream = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.3,
            stream=True,
            stream_options={"include_usage": True},
        )

        async for chunk in stream:
            if chunk.usage is not None:
                prompt_tokens = chunk.usage.prompt_tokens
                completion_tokens = chunk.usage.completion_tokens

            if not chunk.choices:
                continue

            piece = chunk.choices[0].delta.content
            if not piece:
                continue

            raw_parts.append(piece)
            new_text = extractor.feed(piece)
            if new_text:
                yield {"type": "delta", "text": new_text}
    except openai.APIError as e:
        raise _translate_error(e) from e

    raw_reply = "".join(raw_parts)
    content = _parse_content(raw_reply)

    if prompt_tokens is None or completion_tokens is None:
        prompt_chars = sum(len(m["content"]) for m in messages)
        prompt_tokens = max(1, prompt_chars // 4)
        completion_tokens = max(1, len(raw_reply) // 4)

    final = SummarizeResponse(
        result=content,
        usage=build_usage(settings.openai_model, prompt_tokens, completion_tokens),
    )
    yield {"type": "done", **final.model_dump(mode="json")}