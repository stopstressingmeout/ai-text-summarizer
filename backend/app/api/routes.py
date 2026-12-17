from fastapi import APIRouter, HTTPException

from app.llm.summarizer import SummarizerError, summarize
from app.schemas.summary import SummarizeRequest, SummarizeResponse

router = APIRouter()


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_text(request: SummarizeRequest) -> SummarizeResponse:
    try:
        return await summarize(request)
    except SummarizerError as e:
        raise HTTPException(status_code=502, detail=str(e)) from e