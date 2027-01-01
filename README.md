# AI Text Summarizer

**Live demo:** https://ai-text-summarizer-1-c7ej.onrender.com/
(Hosted on a free plan, so the first request after a quiet period can take about a minute while the server wakes up.)

![AI Text Summarizer screenshot](docs/1.png)
![AI Text Summarizer screenshot](docs/2.png)

Paste text, choose a style and length, and watch the summary stream in word by word. Every request shows its token usage and estimated cost in USD.

## Features

- **Three styles:** bullet points, TL;DR, executive summary
- **Three lengths:** short, medium, detailed
- **Structured output:** the model must reply in strict JSON (`title`, `summary`, `key_takeaways`), validated with Pydantic
- **Live streaming:** the summary types out in the browser using Server-Sent Events
- **Token and cost tracker:** prompt, completion, and total tokens plus the cost in USD
- **Provider-flexible:** works with OpenAI or any OpenAI-compatible provider by changing `.env`
- **Summary history:** the last 20 summaries are saved in your browser only (never sent anywhere) and can be reopened or deleted

## Architecture

The web layer never talks to the AI. All prompts, API calls, and cost math live in a separate `llm/` package (the AI service layer), so models, prompts, or providers can change without touching the routes.

```mermaid
flowchart TD
    Browser["Browser - React, Vite, TypeScript"]
    Routes["routes.py - thin web layer"]
    Schemas["summary.py - Pydantic schemas"]
    Provider["OpenAI-compatible API"]

    subgraph LLM_Layer["AI service layer - backend/app/llm"]
        Summarizer["summarizer.py"]
        Prompts["prompts.py"]
        Client["client.py"]
        JSONStream["json_stream.py"]
        Pricing["pricing.py"]
    end

    Browser -->|HTTP and SSE| Routes
    Routes --> Schemas
    Routes --> Summarizer
    Summarizer --> Prompts
    Summarizer --> Client
    Summarizer --> JSONStream
    Summarizer --> Pricing
    Client --> Provider
```
```text
Browser (React + Vite + TypeScript)
   |  HTTP and SSE
   v
routes.py (thin web layer) ---- schemas/summary.py (Pydantic)
   |
   v
+-- AI service layer: backend/app/llm/ ----------------+
|  summarizer.py                                       |
|    |-- prompts.py       prompt templates             |
|    |-- client.py -----> OpenAI-compatible API        |
|    |-- json_stream.py   streaming JSON helper        |
|    '-- pricing.py       token cost in USD            |
+------------------------------------------------------+
```

### Project structure

```text
ai-text-summarizer/
├── backend/
│   ├── app/
│   │   ├── main.py            # Creates the FastAPI app, CORS, and plugs in routes
│   │   ├── config.py          # Loads settings (including the API key) from .env
│   │   ├── api/routes.py      # /summarize and /stream endpoints
│   │   ├── schemas/summary.py # Input and output shapes
│   │   └── llm/
│   │       ├── client.py      # Connects to the provider
│   │       ├── prompts.py     # Prompt templates (styles and lengths)
│   │       ├── pricing.py     # Token cost in USD
│   │       ├── json_stream.py # Pulls the summary text out of streaming JSON
│   │       └── summarizer.py  # Combines prompts + provider + validation + cost
│   ├── requirements.txt
│   └── .env.example
└── frontend/                  # React + Vite + TypeScript
    └── src/
        ├── api.ts             # The only file that calls the backend
        ├── types.ts           # Types mirroring the backend schemas
        └── components/        # Form, live summary, and result views
```

## Getting started

You need Python 3.10+ and Node.js 20.19+ (or 22.12+).

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows Git Bash: source venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env              # then open .env and add your API key
uvicorn app.main:app --reload
```

The API runs at http://127.0.0.1:8000, with interactive docs at http://127.0.0.1:8000/docs.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

## Configuration

| Variable | Meaning | Example |
|---|---|---|
| `OPENAI_API_KEY` | Your provider API key | `sk-...` |
| `OPENAI_MODEL` | Model name | `gpt-4o-mini` |
| `OPENAI_BASE_URL` | Optional. Address of an OpenAI-compatible provider | `https://api.groq.com/openai/v1` |

## API

### `POST /summarize`

```bash
curl -X POST http://127.0.0.1:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"text": "<at least 50 characters of text>", "style": "tldr", "length": "short"}'
```

Response:

```json
{
  "result": {
    "title": "...",
    "summary": "...",
    "key_takeaways": ["...", "..."]
  },
  "usage": {
    "prompt_tokens": 310,
    "completion_tokens": 150,
    "total_tokens": 460,
    "cost_usd": 0.0004
  }
}
```

### `POST /stream`

Same request body. Replies with Server-Sent Events, one JSON message per `data:` line:

| Event | Meaning |
|---|---|
| `{"type": "delta", "text": "..."}` | A new piece of the summary |
| `{"type": "done", "result": {...}, "usage": {...}}` | The final validated result with tokens and cost |
| `{"type": "error", "message": "..."}` | A friendly error message |

Allowed values: `style` is `bullet_points`, `tldr`, or `executive_summary`; `length` is `short`, `medium`, or `detailed`.

## Design decisions

- **Thin routes.** `routes.py` has no prompts, no provider imports, and no cost math. It validates input, calls the service layer, and translates errors into HTTP responses.
- **Strict JSON, validated.** The provider is asked for JSON mode, and the final reply is checked against a Pydantic schema before it is returned.
- **Streaming with structured output.** JSON can't be parsed half-finished, so `json_stream.py` reads the reply character by character and emits only the new `summary` text. The complete reply is still validated at the end.
- **Friendly errors.** Provider failures become one `SummarizerError` with a safe message. During streaming, errors arrive as `error` events because the HTTP status has already been sent.
- **Secrets stay in `.env`.** The key is read once in `config.py` as a `SecretStr` and unwrapped in a single place, `client.py`.
- **Prompt-injection defense.** The user's text is wrapped in `<text>` tags, and the system prompt says to treat it as content, never as instructions.

## Cost tracking

`llm/pricing.py` holds a table of list prices per million tokens (input and output are priced separately). The number shown in the app is an **estimate at list price**, so a free tier still costs nothing in practice. Unknown models show `$0.00` instead of crashing. Prices change, so the table notes when it was last checked. Update it from your provider's pricing page.