export function StepsLine({ steps }: { steps: string[] }) {
  if (steps.length === 0) return null;
  return (
    <div className="mira-stps" aria-live="polite">
      {steps.map((text, index) => (
        <div key={index} className="mira-ok">
          <i>✓</i>
          <span>
            <b>{text}</b>
          </span>
        </div>
      ))}
    </div>
  );
}
