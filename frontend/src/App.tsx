import { useEffect, useRef, useState } from "react";
import "./App.css";
import { streamSummary } from "./api";
import HistoryList from "./components/HistoryList";
import LiveSummary from "./components/LiveSummary";
import SummarizerForm from "./components/SummarizerForm";
import SummaryResult from "./components/SummaryResult";
import ThemeToggle from "./components/ThemeToggle";
import { createEntry } from "./history";
import type { HistoryEntry } from "./history";
import type { SummarizeRequest, SummarizeResponse } from "./types";
import { useHistory } from "./useHistory";
import { useTheme } from "./useTheme";

function App() {
  const { theme, toggleTheme } = useTheme();
  const { entries, addEntry, removeEntry, clearHistory } = useHistory();

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [liveText, setLiveText] = useState("");
  const [data, setData] = useState<SummarizeResponse | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const controllerRef = useRef<AbortController | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    return () => controllerRef.current?.abort();
  }, []);

  async function handleSubmit(request: SummarizeRequest) {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;

    setIsLoading(true);
    setError(null);
    setData(null);
    setSelectedId(null);
    setLiveText("");

    try {
      await streamSummary(
        request,
        {
          onDelta: (text) => setLiveText((previous) => previous + text),
          onDone: (response) => {
            const entry = createEntry(request, response);
            addEntry(entry);
            setSelectedId(entry.id);
            setData(response);
          },
        },
        controller.signal,
      );
    } catch (err) {
      if (controller.signal.aborted) return;
      setLiveText("");
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      if (controllerRef.current === controller) {
        setIsLoading(false);
      }
    }
  }

  function handleSelect(entry: HistoryEntry) {
    setError(null);
    setLiveText("");
    setData(entry.response);
    setSelectedId(entry.id);

    window.requestAnimationFrame(() => {
      resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  return (
    <main className="app">
      <header className="app-header">
        <div>
          <h1>AI Text Summarizer</h1>
          <p className="subtitle">Paste text, pick a style, and get a summary.</p>
        </div>
        <ThemeToggle theme={theme} onToggle={toggleTheme} />
      </header>

      <SummarizerForm isLoading={isLoading} onSubmit={handleSubmit} />

      {isLoading && !liveText && (
        <p className="loading">Thinking... the summary will appear in a moment.</p>
      )}
      {error && <p className="error-box">{error}</p>}
      {!data && liveText && <LiveSummary text={liveText} />}

      <div ref={resultRef}>{data && <SummaryResult data={data} />}</div>

      <HistoryList
        entries={entries}
        selectedId={selectedId}
        isBusy={isLoading}
        onSelect={handleSelect}
        onDelete={removeEntry}
        onClear={clearHistory}
      />
    </main>
  );
}

export default App;