from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings

app = FastAPI(
    title="AI Text Summarizer",
    description="Summarizes text with different styles and lengths using an LLM.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health_check():
    """A simple 'are you alive?' endpoint."""
    return {
        "status": "ok",
        "model": settings.openai_model,
        "api_key_loaded": settings.api_key_is_set,
    }