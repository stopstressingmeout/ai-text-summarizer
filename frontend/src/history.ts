import type {
  SummarizeRequest,
  SummarizeResponse,
  SummaryLength,
  SummaryStyle,
} from "./types";

export const STORAGE_KEY = "summary-history";
export const MAX_HISTORY_ENTRIES = 20;
const PREVIEW_LENGTH = 140;

const STYLES = ["bullet_points", "tldr", "executive_summary"];
const LENGTHS = ["short", "medium", "detailed"];

export interface HistoryEntry {
  id: string;
  createdAt: number; 
  style: SummaryStyle;
  length: SummaryLength;
  preview: string; 
  response: SummarizeResponse;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

// Checks that something read from storage really has the shape we expect.
function isHistoryEntry(value: unknown): value is HistoryEntry {
  if (!isRecord(value)) return false;

  const { id, createdAt, style, length, preview, response } = value;
  if (typeof id !== "string") return false;
  if (typeof createdAt !== "number") return false;
  if (typeof preview !== "string") return false;
  if (typeof style !== "string" || !STYLES.includes(style)) return false;
  if (typeof length !== "string" || !LENGTHS.includes(length)) return false;

  if (!isRecord(response)) return false;
  const { result, usage } = response;
  if (!isRecord(result) || !isRecord(usage)) return false;

  if (typeof result.title !== "string") return false;
  if (typeof result.summary !== "string") return false;
  if (
    !Array.isArray(result.key_takeaways) ||
    !result.key_takeaways.every((point) => typeof point === "string")
  ) {
    return false;
  }

  return ["prompt_tokens", "completion_tokens", "total_tokens", "cost_usd"].every(
    (key) => typeof usage[key] === "number",
  );
}

function makeId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function createEntry(
  request: SummarizeRequest,
  response: SummarizeResponse,
): HistoryEntry {
  const flat = request.text.replace(/\s+/g, " ").trim();
  const preview =
    flat.length > PREVIEW_LENGTH ? `${flat.slice(0, PREVIEW_LENGTH)}...` : flat;

  return {
    id: makeId(),
    createdAt: Date.now(),
    style: request.style,
    length: request.length,
    preview,
    response,
  };
}

export function addToHistory(
  entries: HistoryEntry[],
  entry: HistoryEntry,
): HistoryEntry[] {
  return [entry, ...entries].slice(0, MAX_HISTORY_ENTRIES);
}

export function loadHistory(): HistoryEntry[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];

    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];

    return parsed.filter(isHistoryEntry).slice(0, MAX_HISTORY_ENTRIES);
  } catch {
    return [];
  }
}

export function saveHistory(entries: HistoryEntry[]): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    // Storage can be blocked or full. The app keeps working, it just won't remember.
  }
}