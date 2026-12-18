import json
from types import SimpleNamespace

import httpx
import openai

GOOD_REPLY = {
    "title": "Remote Work and Hiring",
    "summary": "Companies can hire from anywhere, which widens the talent pool.",
    "key_takeaways": ["Hiring is now global", "Team culture is harder to build"],
}


def make_status_error(error_class, status_code, message="provider said no"):
    """Build a real OpenAI error (like AuthenticationError) without any network."""
    request = httpx.Request("POST", "https://fake.provider/v1/chat/completions")
    response = httpx.Response(status_code, request=request)
    return error_class(message, response=response, body=None)


def make_connection_error():
    """Build the error OpenAI raises when the provider can't be reached."""
    request = httpx.Request("POST", "https://fake.provider/v1/chat/completions")
    return openai.APIConnectionError(request=request)


class FakeCompletions:
    """Pretends to be client.chat.completions. Records every call it receives."""

    def __init__(
        self,
        reply=None,
        stream_pieces=None,
        error=None,
        usage=(1200, 400),
        include_stream_usage=True,
    ):
        self.reply = json.dumps(GOOD_REPLY) if reply is None else reply
        self.stream_pieces = stream_pieces
        self.error = error
        self.usage = usage
        self.include_stream_usage = include_stream_usage
        self.calls = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)

        if self.error is not None:
            raise self.error

        if kwargs.get("stream"):
            return self._stream()

        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.reply))],
            usage=SimpleNamespace(
                prompt_tokens=self.usage[0], completion_tokens=self.usage[1]
            ),
        )

    async def _stream(self):
        pieces = self.stream_pieces
        if pieces is None:
            pieces = [self.reply[i : i + 7] for i in range(0, len(self.reply), 7)]

        for piece in pieces:
            yield SimpleNamespace(
                usage=None,
                choices=[SimpleNamespace(delta=SimpleNamespace(content=piece))],
            )

        if self.include_stream_usage:
            # Real providers send token counts in one last piece with no choices.
            yield SimpleNamespace(
                usage=SimpleNamespace(
                    prompt_tokens=self.usage[0], completion_tokens=self.usage[1]
                ),
                choices=[],
            )


class FakeClient:
    """Pretends to be the AsyncOpenAI client."""

    def __init__(self, **options):
        self.completions = FakeCompletions(**options)
        self.chat = SimpleNamespace(completions=self.completions)

    @property
    def calls(self):
        return self.completions.calls


def parse_sse(text):
    """Turn the raw 'data: {...}' stream text into a list of event dictionaries."""
    events = []
    for block in text.split("\n\n"):
        block = block.strip()
        if block.startswith("data: "):
            events.append(json.loads(block[len("data: ") :]))
    return events