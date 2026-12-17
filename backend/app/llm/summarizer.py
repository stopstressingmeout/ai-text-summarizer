import logging

import openai
from pydantic import ValidationError

from app.config import settings
from app.llm.client import get_client
from app.llm.pricing import build_usage
from app.llm.prompts import build_messages
from app.schemas.summary import SummarizeRequest, SummarizeResponse, SummaryContent

logger = logging.getLogger(__name__)


class SummarizerError(Exception):
    pass
    


async def summarize(request: SummarizeRequest) -> SummarizeResponse:
    try:
        client = get_client()
    except RuntimeError as e:
        raise SummarizerError(str(e)) from e

    messages = build_messages(request.text, request.style, request.length)

    try:
        response = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.3,
        )
    except openai.AuthenticationError as e:
        raise SummarizerError(
            "The AI provider rejected the API key. Check OPENAI_API_KEY in .env."
        ) from e
    except openai.RateLimitError as e:
        raise SummarizerError(
            "The AI provider says the rate limit was hit or credits ran out."
        ) from e
    except openai.NotFoundError as e:
        raise SummarizerError(
            f"The model '{settings.openai_model}' was not found. "
            "Check OPENAI_MODEL and OPENAI_BASE_URL in .env."
        ) from e
    except openai.BadRequestError as e:
        logger.error("Provider rejected the request: %s", e)
        raise SummarizerError(
            "The AI provider rejected the request. The model may not support JSON mode."
        ) from e
    except openai.APIConnectionError as e:
        raise SummarizerError("Could not reach the AI provider. Check your internet.") from e
    except openai.APIError as e:
        logger.error("Unexpected provider error: %s", e)
        raise SummarizerError("The AI provider returned an error. Please try again.") from e

    raw_reply = response.choices[0].message.content
    if not raw_reply:
        raise SummarizerError("The AI returned an empty reply. Please try again.")

    try:
        content = SummaryContent.model_validate_json(raw_reply)
    except ValidationError as e:
        raise SummarizerError(
            "The AI reply did not match the expected JSON format. Please try again."
        ) from e

    usage = response.usage
    prompt_tokens = usage.prompt_tokens if usage else 0
    completion_tokens = usage.completion_tokens if usage else 0

    return SummarizeResponse(
        result=content,
        usage=build_usage(settings.openai_model, prompt_tokens, completion_tokens),
    )