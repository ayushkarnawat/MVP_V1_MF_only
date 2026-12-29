import { useEffect, useState } from "react";
import type { Do, Row, RowStyle } from "../types";

function TimelineRows({ rows, staticMode }: { rows: Row[]; staticMode: boolean }) {
  const reducedMotion = typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const immediate = staticMode || reducedMotion;
  const [visibleCount, setVisibleCount] = useState(immediate ? rows.length : Math.min(1, rows.length));

  useEffect(() => {
    if (immediate) {
      setVisibleCount(rows.length);
      return;
    }
    setVisibleCount(Math.min(1, rows.length));
    if (rows.length <= 1) return;
    const timers: ReturnType<typeof setTimeout>[] = [];
    for (let j = 1; j < rows.length; j++) {
      timers.push(setTimeout(() => setVisibleCount(j + 1), j * 380));
    }
    return () => timers.forEach(clearTimeout);
  }, [rows, immediate]);

  return (
    <ol className="mira-tl">
      {rows.slice(0, visibleCount).map((r, i) => (
        <li key={i} className={r.mark ? `mira-${r.mark}` : ""}>
          <b>{r.label}</b>
          {r.sub && <span>{r.sub}</span>}
        </li>
      ))}
    </ol>
  );
}

export function Rows({
  style,
  head,
  rows,
  staticMode = false,
  onAction,
  cardMarginTop,
}: {
  style: RowStyle;
  head?: string[];
  rows: Row[];
  staticMode?: boolean;
  onAction?: (d: Do) => void;
  cardMarginTop?: number;
}) {
  switch (style) {
    case "facts":
      return (
        <div className="mira-fact">
          {rows.map((r, i) => (
            <div key={i}>
              {r.label}
              <b
                style={
                  r.tone === "up"
                    ? { color: "var(--mira-ps)" }
                    : r.tone === "down"
                      ? { color: "var(--mira-ng)" }
                      : undefined
                }
              >
                {r.value}
              </b>
            </div>
          ))}
        </div>
      );
    case "lines":
      return (
        <>
          {rows.map((r, i) => (
            <div key={i} className={r.total ? "mira-ln mira-t" : "mira-ln"}>
              <span>{r.label}</span>
              <span>{r.value}</span>
            </div>
          ))}
        </>
      );
    case "bars":
      return (
        <>
          {rows.map((r, i) => {
            const isDown = r.tone === "down";
            const width = `${r.bar ?? 0}%`;
            return (
              <div key={i} className="mira-fr">
                <span>{r.label}</span>
                <span className="mira-bx">
                  <i
                    style={
                      isDown
                        ? { right: "66%", width, background: "var(--mira-ng)" }
                        : { left: "34%", width, background: "var(--mira-ac)" }
                    }
                  />
                </span>
                <span style={{ color: isDown ? "var(--mira-ng)" : "var(--mira-ps)" }}>
                  {r.value}
                </span>
              </div>
            );
          })}
        </>
      );
    case "overlap":
      return (
        <div className="mira-ovb">
          {rows.map((r, i) => (
            <div key={i} className="mira-r">
              <span>{r.label}</span>
              <span className="mira-t">
                <i style={{ width: `${r.bar ?? 0}%` }} />
              </span>
              <span>{r.value}</span>
            </div>
          ))}
        </div>
      );
    case "table":
      return (
        <div className="mira-tb">
          {head && (
            <div className="mira-h">
              {head.map((h, i) => (
                <span key={i}>{h}</span>
              ))}
            </div>
          )}
          {rows.map((r, i) => (
            <div key={i} className={r.warn ? "mira-w" : undefined}>
              <span>{r.label}</span>
              {(r.cells ?? []).map((cell, j) => (
                <span key={j} className={r.warn && j === 0 ? "mira-ed" : undefined}>
                  {cell}
                </span>
              ))}
            </div>
          ))}
        </div>
      );
    case "checks":
      return (
        <>
          {rows.map((r, i) => (
            <div key={i} className="mira-cl">
              <span
                className={
                  r.mark === "ok"
                    ? "mira-ck mira-ok"
                    : r.mark === "q"
                      ? "mira-ck mira-q"
                      : "mira-ck mira-nn"
                }
              >
                {r.mark_text ?? (r.mark === "ok" ? "✓" : "")}
              </span>
              <div>
                <b>{r.label}</b>
                {r.sub && <p>{r.sub}</p>}
              </div>
            </div>
          ))}
        </>
      );
    case "steps":
      return (
        <div className="mira-stps">
          {rows.map((r, i) => (
            <div
              key={i}
              className={
                r.mark === "skip" ? "mira-skip" : r.mark === "ask" ? "mira-ask" : "mira-ok"
              }
            >
              <i>{r.mark === "skip" ? "–" : r.mark === "ask" ? "?" : "✓"}</i>
              <span>
                <b>{r.label}</b>
                {r.sub && <small>{r.sub}</small>}
              </span>
            </div>
          ))}
        </div>
      );
    case "timeline":
      return <TimelineRows rows={rows} staticMode={staticMode} />;
    case "cards":
      return (
        <>
          {rows.map((r, i) => (
            <div key={i} className="mira-sg" style={cardMarginTop !== undefined ? { marginTop: cardMarginTop } : undefined}>
              <b>{r.label}</b>
              {r.sub && <p>{r.sub}</p>}
              {r.actions && r.actions.length > 0 && (
                <div className="mira-lgb">
                  {r.actions.map((action, j) => (
                    <button
                      key={j}
                      className={action.primary ? "mira-pl mira-s" : "mira-pl"}
                      type="button"
                      tabIndex={staticMode ? -1 : undefined}
                      onClick={() => onAction?.(action.do)}
                    >
                      {action.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </>
      );
    case "fields":
      return (
        <div className="mira-edt">
          {rows.map((r, i) => (
            <div key={i} className={r.warn ? "mira-w" : undefined}>
              <small>{r.label}</small>
              <b>{r.value}</b>
            </div>
          ))}
        </div>
      );
    case "opposite":
      return (
        <div className="mira-opp">
          {rows.length >= 2 && (
            <>
              <div>
                <small>{rows[0].sub}</small>
                <b>{rows[0].label}</b>
              </div>
              <span>{rows[0].value}</span>
              <div>
                <small>{rows[1].sub}</small>
                <b>{rows[1].label}</b>
              </div>
            </>
          )}
        </div>
      );
  }
}
