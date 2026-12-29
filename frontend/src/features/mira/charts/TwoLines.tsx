import type { Point } from "../types";

export interface TwoLinesProps {
  points: Point[];
  plain: string;
  dashedLabel?: string;
  solidLabel?: string;
}

export function TwoLines({ points, plain, dashedLabel, solidLabel }: TwoLinesProps) {
  if (points.length === 0) return null;

  const nums = points.flatMap(p => [Number(p.y) || 0, p.y2 !== undefined ? Number(p.y2) || 0 : 0]);
  const min = Math.min(...nums);
  const max = Math.max(...nums, min + 1);
  const toX = (i: number) => Math.round(4 + (i / Math.max(points.length - 1, 1)) * 385);
  const toY = (v: number) => Math.round(206 - ((v - min) / (max - min)) * 185);

  const d2 = points.map((p, i) => `${i === 0 ? "M" : "L"}${toX(i)} ${toY(Number(p.y2 ?? p.y) || 0)}`).join("");
  const d1 = points.map((p, i) => `${i === 0 ? "M" : "L"}${toX(i)} ${toY(Number(p.y) || 0)}`).join("");

  const markerIndex = points.findIndex((p, i) => i < points.length - 1 && (p.tone === "down" || Boolean(p.label)));
  const marker = markerIndex >= 0 ? points[markerIndex] : null;
  const markerX = markerIndex >= 0 ? toX(markerIndex) : 0;
  const markerY = marker ? toY(Number(marker.y) || 0) : 0;

  const last = points[points.length - 1];
  const leftText = dashedLabel ?? last.label;
  const rightText = solidLabel ?? last.amount;

  return (
    <>
      <svg viewBox="0 0 410 238" className="mira-two" role="img" aria-label={plain}>
        <path
          d={d2}
          fill="none"
          stroke="var(--mira-ts)"
          strokeWidth="2.5"
          strokeDasharray="6 5"
        />
        <path d={d1} fill="none" stroke="var(--mira-ac)" strokeWidth="3" />
        {marker && (
          <circle
            cx={markerX}
            cy={markerY}
            r="6"
            fill="var(--mira-pn)"
            stroke="var(--mira-ng)"
            strokeWidth="3"
          />
        )}
        <text x="4" y="234">
          {points[0].x}
        </text>
        <text x="389" y="234" textAnchor="end">
          {last.x}
        </text>
        {marker?.label && (
          <text x={markerX - 10} y={Math.round(markerY - 19)} textAnchor="end">
            {marker.label}
          </text>
        )}
      </svg>
      {(leftText || rightText) && (
        <div className="mira-crl">
          {leftText && (
            <span>
              <i className="mira-da"></i>
              {leftText}
            </span>
          )}
          {rightText && (
            <span>
              <i style={{ background: "var(--mira-ac)" }}></i>
              {rightText}
            </span>
          )}
        </div>
      )}
    </>
  );
}
