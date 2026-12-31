import type { Point } from "../types";

export interface TwoLinesProps {
  points: Point[];
  plain: string;
  dashedLabel?: string;
  solidLabel?: string;
}

export function TwoLines({ points, plain, dashedLabel, solidLabel }: TwoLinesProps) {
  if (points.length === 0) return null;

  // A missing value leaves a gap at that place. It is never drawn as 0 or as the other line.
  const num = (v?: string | null) => (v == null || v.trim() === "" || !Number.isFinite(Number(v)) ? null : Number(v));
  const nums = points.flatMap(p => [num(p.y), num(p.y2)]).filter((v): v is number => v !== null);
  if (nums.length === 0) return null;
  const min = Math.min(...nums);
  const max = Math.max(...nums, min + 1);
  const toX = (i: number) => Math.round(4 + (i / Math.max(points.length - 1, 1)) * 385);
  const toY = (v: number) => Math.round(206 - ((v - min) / (max - min)) * 185);
  const draw = (values: (number | null)[]) => {
    const known = values.flatMap((v, i) => (v === null ? [] : [[toX(i), toY(v)]]));
    if (known.length === 1) return `M${known[0][0]} ${known[0][1]}h6`;   // one point alone still shows
    return known.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x} ${y}`).join("");
  };
  const d2 = draw(points.map(p => num(p.y2)));
  const d1 = draw(points.map(p => num(p.y)));

  const markerIndex = points.findIndex((p, i) => i < points.length - 1 && num(p.y) !== null && (p.tone === "down" || Boolean(p.label)));
  const marker = markerIndex >= 0 ? points[markerIndex] : null;
  const markerX = markerIndex >= 0 ? toX(markerIndex) : 0;
  const markerY = marker ? toY(num(marker.y) ?? min) : 0;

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
