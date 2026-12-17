interface LiveSummaryProps {
  text: string;
}

export default function LiveSummary({ text }: LiveSummaryProps) {
  return (
    <section className="card live">
      <p className="live-label">Writing summary...</p>
      <p className="summary-text">
        {text}
        <span className="cursor" aria-hidden="true" />
      </p>
    </section>
  );
}