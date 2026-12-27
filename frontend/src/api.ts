import { API_BASE_URL } from "./config";
import type {
  StreamEvent,
  StreamHandlers,
  SummarizeRequest,
  SummarizeResponse,
} from "./types";

function extractErrorMessage(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;

    if (typeof detail === "string") return detail;

    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: unknown };
      if (typeof first.msg === "string") return first.msg;
    }
  }
  return `Request failed with status ${status}.`;
}

async function readErrorResponse(response: Response): Promise<Error> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // The error reply wasn't JSON, so we fall back to the status code.
  }
  return new Error(extractErrorMessage(body, response.status));
}

export async function summarizeText(
  request: SummarizeRequest,
): Promise<SummarizeResponse> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/summarize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
  } catch (error) {
    throw new Error("Can't reach the backend. Is it running?", { cause: error });
  }

  if (!response.ok) {
    throw await readErrorResponse(response);
  }

  return (await response.json()) as SummarizeResponse;
}

export async function streamSummary(
  request: SummarizeRequest,
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error("Can't reach the backend. Is it running?", { cause: error });
  }

  if (!response.ok) {
    throw await readErrorResponse(response);
  }

  if (!response.body) {
    throw new Error("Your browser could not read the streaming response.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finished = false;

  function handleMessage(rawMessage: string): void {
    const payload = rawMessage
      .split("\n")
      .filter((line) => line.startsWith("data: "))
      .map((line) => line.slice("data: ".length))
      .join("\n");

    if (!payload) return;

    let event: StreamEvent;
    try {
      event = JSON.parse(payload) as StreamEvent;
    } catch (error) {
      throw new Error("Failed to parse streaming response.", { cause: error });
    }

    if (event.type === "delta") {
      handlers.onDelta(event.text);
    } else if (event.type === "done") {
      finished = true;
      handlers.onDone({ result: event.result, usage: event.usage });
    } else if (event.type === "error") {
      throw new Error(event.message);
    }
  }

  function failRead(error: unknown): never {
    if (signal?.aborted) throw error;
    throw new Error("The connection was interrupted. Please try again.", {
      cause: error,
    });
  }

  let chunk = await reader.read().catch(failRead);

  while (!chunk.done) {
    buffer += decoder.decode(chunk.value, { stream: true });

    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const rawMessage = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      handleMessage(rawMessage);
      boundary = buffer.indexOf("\n\n");
    }

    chunk = await reader.read().catch(failRead);
  }

  if (!finished) {
    throw new Error("The summary ended unexpectedly. Please try again.");
  }
}