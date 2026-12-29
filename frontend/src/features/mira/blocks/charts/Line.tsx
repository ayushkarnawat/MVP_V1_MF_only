import type { Point } from "../../types";

export function Line({ points, plain }: { points: Point[]; plain: string }) {
  if (points.length === 0) return null;
  const nums = points.flatMap(p => [Number(p.y) || 0, p.y2 !== undefined ? Number(p.y2) || 0 : 0]);
  const min = Math.min(...nums);
  const max = Math.max(...nums, min + 1);
  const toX = (i: number) => Math.round(4 + (i / Math.max(points.length - 1, 1)) * 385);
  const toY = (v: number) => Math.round(206 - ((v - min) / (max - min)) * 185);

  const d1 = points.map((p, i) => `${i === 0 ? "M" : "L"}${toX(i)} ${toY(Number(p.y) || 0)}`).join("");
  const hasY2 = points.some(p => p.y2 !== undefined);
  const d2 = hasY2
    ? points.map((p, i) => `${i === 0 ? "M" : "L"}${toX(i)} ${toY(Number(p.y2 ?? p.y) || 0)}`).join("")
    : null;

  return (
    <svg viewBox="0 0 410 238" className="mira-two" role="img" aria-label={plain}>
      {d2 && (
        <path
          d={d2}
          fill="none"
          stroke="var(--mira-ts)"
          strokeWidth="2.5"
          strokeDasharray="6 5"
        />
      )}
      <path d={d1} fill="none" stroke="var(--mira-ac)" strokeWidth="3" />
      <text x="4" y="234">
        {points[0].x}
      </text>
      <text x="389" y="234" textAnchor="end">
        {points[points.length - 1].x}
      </text>
    </svg>
  );
}
