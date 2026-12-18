import json
import logging
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.llm.summarizer import SummarizerError, summarize, summarize_stream
from app.schemas.summary import SummarizeRequest, SummarizeResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_text(request: SummarizeRequest) -> SummarizeResponse:
    """Summarize the given text in the chosen style and length."""
    try:
        return await summarize(request)
    except SummarizerError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


def _sse(event: dict[str, Any]) -> str:
    """Format one event the way Server-Sent Events expects: 'data: ...' and a blank line."""
    return f"data: {json.dumps(event)}\n\n"


async def _event_stream(request: SummarizeRequest) -> AsyncIterator[str]:
    """Turn the summarizer's events into SSE text. Errors become 'error' events."""
    try:
        async for event in summarize_stream(request):
            yield _sse(event)
    except SummarizerError as e:
        yield _sse({"type": "error", "message": str(e)})
    except Exception:
        logger.exception("Unexpected error while streaming")
        yield _sse({"type": "error", "message": "Something went wrong. Please try again."})


@router.post("/stream")
async def stream_summary(request: SummarizeRequest) -> StreamingResponse:
    """Summarize the given text, streaming the summary as it is written."""
    return StreamingResponse(
        _event_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )