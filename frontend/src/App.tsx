import { useEffect, useRef, useState } from "react";
import "./App.css";
import { streamSummary } from "./api";
import LiveSummary from "./components/LiveSummary";
import SummarizerForm from "./components/SummarizerForm";
import SummaryResult from "./components/SummaryResult";
import ThemeToggle from "./components/ThemeToggle";
import type { SummarizeRequest, SummarizeResponse } from "./types";
import { useTheme } from "./useTheme";

function App() {
  const { theme, toggleTheme } = useTheme();

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [liveText, setLiveText] = useState("");
  const [data, setData] = useState<SummarizeResponse | null>(null);

  const controllerRef = useRef<AbortController | null>(null);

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
    setLiveText("");

    try {
      await streamSummary(
        request,
        {
          onDelta: (text) => setLiveText((previous) => previous + text),
          onDone: (response) => setData(response),
        },
        controller.signal,
      );
    } catch (err) {
      // A cancelled request is not an error. A newer request replaced it.
      if (controller.signal.aborted) return;
      setLiveText("");
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      if (controllerRef.current === controller) {
        setIsLoading(false);
      }
    }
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
      {data && <SummaryResult data={data} />}
    </main>
  );
}

export default App;