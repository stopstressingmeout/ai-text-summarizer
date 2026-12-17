
export type SummaryStyle = "bullet_points" | "tldr" | "executive_summary";
export type SummaryLength = "short" | "medium" | "detailed";

export interface SummarizeRequest {
  text: string;
  style: SummaryStyle;
  length: SummaryLength;
}

export interface SummaryContent {
  title: string;
  summary: string;
  key_takeaways: string[];
}

export interface UsageInfo {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  cost_usd: number;
}

export interface SummarizeResponse {
  result: SummaryContent;
  usage: UsageInfo;
}

export const STYLE_OPTIONS: { value: SummaryStyle; label: string }[] = [
  { value: "bullet_points", label: "Bullet points" },
  { value: "tldr", label: "TL;DR (casual)" },
  { value: "executive_summary", label: "Executive summary" },
];

export const LENGTH_OPTIONS: { value: SummaryLength; label: string }[] = [
  { value: "short", label: "Short (~40 words)" },
  { value: "medium", label: "Medium (~100 words)" },
  { value: "detailed", label: "Detailed (~200 words)" },
];

export const MIN_TEXT_LENGTH = 50;
export const MAX_TEXT_LENGTH = 20000;

export type StreamEvent =
  | { type: "delta"; text: string }
  | { type: "done"; result: SummaryContent; usage: UsageInfo }
  | { type: "error"; message: string };

// Functions the page gives to the streaming code.
export interface StreamHandlers {
  onDelta: (text: string) => void;
  onDone: (response: SummarizeResponse) => void;
}