import type { StatusTone } from "./copy/U1";
import "./panel.css";

export interface ResultLineProps {
  tone: StatusTone;
  title: string;
  note?: string;
}

export function ResultLine({ tone, title, note }: ResultLineProps) {
  return (
    <div className="amc-result">
      <span className={`amc-result-title amc-tone-${tone}`}>{title}</span>
      {note ? <span className="amc-result-note">{note}</span> : null}
    </div>
  );
}
