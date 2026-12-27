import { useEffect, useState } from "react";

export default function LoadingMessage() {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => setIsSlow(true), 8000);
    return () => window.clearTimeout(timer);
  }, []);

  return (
    <p className="loading" role="status">
      {isSlow
        ? "Still working... If the server was asleep, the first request can take about a minute."
        : "Thinking... the summary will appear in a moment."}
    </p>
  );
}