import type { Row } from "../types";

export function Quote({
  kind,
  text,
  small,
  rows,
}: {
  kind: "note" | "paper";
  text: string;
  small: string;
  rows?: Row[];
}) {
  if (kind === "note") {
    return (
      <div className="mira-qt">
        {text}
        <small>{small}</small>
      </div>
    );
  }
  return (
    <div className="mira-docu">
      <div className="mira-dh">
        <span>
          <b>{text}</b>
          {small}
        </span>
      </div>
      <div className="mira-pgx">
        <div className="mira-fa" style={{ width: "46%" }}></div>
        {(rows ?? []).map((r, i) => (
          <div key={i} className={r.total ? "mira-hl" : undefined}>
            <span>{r.label}</span>
            <span>{r.value}</span>
          </div>
        ))}
        <div className="mira-fa" style={{ width: "72%" }}></div>
      </div>
    </div>
  );
}
