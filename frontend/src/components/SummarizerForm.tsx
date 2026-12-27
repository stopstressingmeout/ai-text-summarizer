import { useRef, useState } from "react";
import type { ChangeEvent, DragEvent, FormEvent } from "react";
import "./FileUpload.css";
import { FILE_INPUT_ACCEPT, FileLoadError, readTextFile } from "../fileReader";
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

interface FileNotice {
  kind: "success" | "warning" | "error";
  text: string;
}

export default function SummarizerForm({
  isLoading,
  onSubmit,
}: SummarizerFormProps) {
  const [text, setText] = useState("");
  const [style, setStyle] = useState<SummaryStyle>("bullet_points");
  const [length, setLength] = useState<SummaryLength>("medium");
  const [notice, setNotice] = useState<FileNotice | null>(null);
  const [isReadingFile, setIsReadingFile] = useState(false);
  const [isDragging, setIsDragging] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const isBusy = isLoading || isReadingFile;
  const trimmedLength = text.trim().length;
  const isTooShort = trimmedLength < MIN_TEXT_LENGTH;
  const canSubmit = !isBusy && !isTooShort;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;
    onSubmit({ text: text.trim(), style, length });
  }

  async function loadFile(file: File) {
    setNotice(null);
    setIsReadingFile(true);

    try {
      const loaded = await readTextFile(file);

      if (
        text.trim().length > 0 &&
        !window.confirm("Replace the text in the box with this file?")
      ) {
        return;
      }

      setText(loaded.text);
      setNotice(
        loaded.truncated
          ? {
              kind: "warning",
              text: `Loaded ${loaded.name}, but it is longer than ${MAX_TEXT_LENGTH.toLocaleString()} characters, so only the beginning was used.`,
            }
          : { kind: "success", text: `Loaded ${loaded.name}.` },
      );
    } catch (error) {
      setNotice({
        kind: "error",
        text:
          error instanceof FileLoadError
            ? error.message
            : "Could not read that file.",
      });
    } finally {
      setIsReadingFile(false);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) void loadFile(file);
  }

  function isFileDrag(event: DragEvent<HTMLDivElement>): boolean {
    return Array.from(event.dataTransfer.types).includes("Files");
  }

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    if (!isFileDrag(event)) return;
    event.preventDefault();
    if (!isBusy) setIsDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLDivElement>) {
    if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
      setIsDragging(false);
    }
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    if (!isFileDrag(event)) return; 
    event.preventDefault();
    setIsDragging(false);
    if (isBusy) return;

    const files = event.dataTransfer.files;
    if (files.length > 1) {
      setNotice({ kind: "error", text: "Please drop one file at a time." });
      return;
    }
    if (files.length === 1) void loadFile(files[0]);
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="field-row">
        <label className="field-label" htmlFor="text-input">
          Text to summarize
        </label>
        <button
          className="upload-button"
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isBusy}
        >
          {isReadingFile ? "Reading file..." : "Upload .txt or .md"}
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept={FILE_INPUT_ACCEPT}
          onChange={handleFileChange}
          hidden
        />
      </div>

      <div
        className={isDragging ? "dropzone dragging" : "dropzone"}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <textarea
          id="text-input"
          className="text-input"
          rows={9}
          maxLength={MAX_TEXT_LENGTH}
          placeholder="Paste text here, or drop a .txt or .md file..."
          value={text}
          onChange={(event) => {
            setText(event.target.value);
            setNotice(null);
          }}
          disabled={isBusy}
        />
        {isDragging && <div className="drop-overlay">Drop the file to load it</div>}
      </div>

      <p className={isTooShort ? "counter warn" : "counter"}>
        {trimmedLength.toLocaleString()} / {MAX_TEXT_LENGTH.toLocaleString()}{" "}
        characters
        {isTooShort && ` (at least ${MIN_TEXT_LENGTH} needed)`}
      </p>

      {notice && (
        <p
          className={`file-notice ${notice.kind}`}
          role={notice.kind === "error" ? "alert" : "status"}
        >
          {notice.text}
        </p>
      )}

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