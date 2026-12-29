import type { Point } from "../../types";

export function Sure({ points, plain }: { points: Point[]; plain: string }) {
  const first = points[0];
  if (!first) return null;
  const pct = Math.min(100, Math.max(0, Number(first.y) || 0));
  return (
    <div className="mira-sure" role="img" aria-label={plain}>
      <span>{first.x}</span>
      <i>
        <u style={{ width: `${pct}%` }} />
      </i>
      <b>{first.label ?? ""}</b>
    </div>
  );
}
