import type { Row } from "../types";

export interface ClaimsProps {
  rows: Row[];
  id?: string;
}

export function Claims({ rows, id }: ClaimsProps) {
  const items = rows.map((r, i) => (
    <div key={i} className="mira-cl" data-claim={i + 1}>
      <span
        className={
          r.mark === "ok"
            ? "mira-ck mira-ok"
            : r.mark === "q"
              ? "mira-ck mira-q"
              : "mira-ck mira-nn"
        }
      >
        {r.mark_text ?? (r.mark === "ok" ? "✓" : r.mark === "q" ? "?" : "–")}
      </span>
      <div>
        <b>{r.label}</b>
        {r.sub && <p>{r.sub}</p>}
      </div>
    </div>
  ));

  return id ? <div id={id}>{items}</div> : <>{items}</>;
}
