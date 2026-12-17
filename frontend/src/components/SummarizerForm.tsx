import { useState } from "react";
import type { FormEvent } from "react";
import {
  LENGTH_OPTIONS,
  MAX_TEXT_LENGTH,
  MIN_TEXT_LENGTH,
  STYLE_OPTIONS,
} from "../types";
import type { SummarizeRequest, SummaryLength, SummaryStyle } from "../types";

interface SummarizerFormProps {
  isLoading: boolean;
  onSubmit: (request: SummarizeRequest) => void;
}

export default function SummarizerForm({
  isLoading,
  onSubmit,
}: SummarizerFormProps) {
  const [text, setText] = useState("");
  const [style, setStyle] = useState<SummaryStyle>("bullet_points");
  const [length, setLength] = useState<SummaryLength>("medium");

  const trimmedLength = text.trim().length;
  const isTooShort = trimmedLength < MIN_TEXT_LENGTH;
  const canSubmit = !isLoading && !isTooShort;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;
    onSubmit({ text: text.trim(), style, length });
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <label className="field-label" htmlFor="text-input">
        Text to summarize
      </label>
      <textarea
        id="text-input"
        className="text-input"
        rows={9}
        maxLength={MAX_TEXT_LENGTH}
        placeholder="Paste an article, email, or notes here..."
        value={text}
        onChange={(event) => setText(event.target.value)}
        disabled={isLoading}
      />
      <p className={isTooShort ? "counter warn" : "counter"}>
        {trimmedLength.toLocaleString()} / {MAX_TEXT_LENGTH.toLocaleString()}{" "}
        characters
        {isTooShort && ` (at least ${MIN_TEXT_LENGTH} needed)`}
      </p>

      <div className="options">
        <div className="option">
          <label className="field-label" htmlFor="style-select">
            Style
          </label>
          <select
            id="style-select"
            value={style}
            onChange={(event) => setStyle(event.target.value as SummaryStyle)}
            disabled={isLoading}
          >
            {STYLE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="option">
          <label className="field-label" htmlFor="length-select">
            Length
          </label>
          <select
            id="length-select"
            value={length}
            onChange={(event) => setLength(event.target.value as SummaryLength)}
            disabled={isLoading}
          >
            {LENGTH_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <button className="primary-button" type="submit" disabled={!canSubmit}>
        {isLoading ? "Summarizing..." : "Summarize"}
      </button>
    </form>
  );
}