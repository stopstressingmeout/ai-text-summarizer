import { useEffect, useState } from "react";
import { formatCost } from "../format";
import type { SummarizeResponse, SummaryContent } from "../types";

interface SummaryResultProps {
  data: SummarizeResponse;
}

type CopyState = "idle" | "copied" | "failed";

function buildCopyText(result: SummaryContent): string {
  const points = result.key_takeaways.map((point) => `- ${point}`).join("\n");
  return `${result.title}\n\n${result.summary}\n\nKey takeaways:\n${points}`;
}

export default function SummaryResult({ data }: SummaryResultProps) {
  const { result, usage } = data;
  const [copyState, setCopyState] = useState<CopyState>("idle");

  useEffect(() => {
    if (copyState === "idle") return;
    const timer = window.setTimeout(() => setCopyState("idle"), 2000);
    return () => window.clearTimeout(timer);
  }, [copyState]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(buildCopyText(result));
      setCopyState("copied");
    } catch {
      setCopyState("failed");
    }
  }

  const copyLabel =
    copyState === "copied"
      ? "Copied!"
      : copyState === "failed"
        ? "Copy failed"
        : "Copy";

  return (
    <section className="card result">
      <div className="result-header">
        <h2 className="result-title">{result.title}</h2>
        <button className="copy-button" type="button" onClick={handleCopy}>
          {copyLabel}
        </button>
      </div>

      {}
      <p className="summary-text">{result.summary}</p>

      <h3>Key takeaways</h3>
      <ul className="takeaways">
        {result.key_takeaways.map((point, index) => (
          <li key={index}>{point}</li>
        ))}
      </ul>

      <div className="usage">
        <span>{usage.prompt_tokens.toLocaleString()} tokens in</span>
        <span>{usage.completion_tokens.toLocaleString()} tokens out</span>
        <span>{usage.total_tokens.toLocaleString()} total</span>
        <span
          className="cost"
          title="Estimated from the provider's list price. Free tiers cost nothing."
        >
          Est. cost: {formatCost(usage.cost_usd)}
        </span>      </div>
    </section>
  );
}