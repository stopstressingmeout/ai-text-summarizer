import { useEffect, useRef, useState } from "react";
import "./App.css";
import { streamSummary } from "./api";
import LiveSummary from "./components/LiveSummary";
import SummarizerForm from "./components/SummarizerForm";
import SummaryResult from "./components/SummaryResult";
import type { SummarizeRequest, SummarizeResponse } from "./types";

function App() {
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
      <h1>AI Text Summarizer</h1>
      <p className="subtitle">Paste text, pick a style, and get a summary.</p>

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