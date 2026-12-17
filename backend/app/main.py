from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings

app = FastAPI(
    title="AI Text Summarizer",
    description="Summarizes text with different styles and lengths using OpenAI.",
    version="0.3.0",
)

# The "guest list": which web pages may talk to this API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Plug in the endpoints defined in api/routes.py.
app.include_router(router)


@app.get("/health")
def health_check():
    """A simple 'are you alive?' endpoint."""
    return {
        "status": "ok",
        "model": settings.openai_model,
        "api_key_loaded": settings.api_key_is_set,
    }