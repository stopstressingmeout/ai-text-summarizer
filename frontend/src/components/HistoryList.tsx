import "./HistoryList.css";
import { formatDateTime } from "../format";
import type { HistoryEntry } from "../history";
import { LENGTH_OPTIONS, STYLE_OPTIONS } from "../types";

interface HistoryListProps {
  entries: HistoryEntry[];
  selectedId: string | null;
  isBusy: boolean;
  onSelect: (entry: HistoryEntry) => void;
  onDelete: (id: string) => void;
  onClear: () => void;
}

function labelFor(
  options: { value: string; label: string }[],
  value: string,
): string {
  return options.find((option) => option.value === value)?.label ?? value;
}

export default function HistoryList({
  entries,
  selectedId,
  isBusy,
  onSelect,
  onDelete,
  onClear,
}: HistoryListProps) {
  if (entries.length === 0) return null;

  function handleClear() {
    if (window.confirm("Delete all saved summaries from this browser?")) {
      onClear();
    }
  }

  return (
    <section className="card" aria-labelledby="history-heading">
      <div className="history-header">
        <h2 id="history-heading">History</h2>
        <button className="link-button" type="button" onClick={handleClear}>
          Clear all
        </button>
      </div>

      <ul className="history-list">
        {entries.map((entry) => {
          const title = entry.response.result.title;
          const isSelected = entry.id === selectedId;

          return (
            <li
              key={entry.id}
              className={isSelected ? "history-item selected" : "history-item"}
            >
              <button
                className="history-open"
                type="button"
                onClick={() => onSelect(entry)}
                disabled={isBusy}
                aria-current={isSelected ? "true" : undefined}
              >
                <span className="history-title">{title}</span>
                <span className="history-meta">
                  {labelFor(STYLE_OPTIONS, entry.style)} ·{" "}
                  {labelFor(LENGTH_OPTIONS, entry.length)} ·{" "}
                  {formatDateTime(entry.createdAt)}
                </span>
                <span className="history-preview">{entry.preview}</span>
              </button>

              <button
                className="history-delete"
                type="button"
                onClick={() => onDelete(entry.id)}
                aria-label={`Delete "${title}" from history`}
                title="Delete"
              >
                ×
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}