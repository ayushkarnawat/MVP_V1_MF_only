import type { Point } from "../../types";

export function Lots({ points, plain }: { points: Point[]; plain: string }) {
  return (
    <div className="mira-lots" role="img" aria-label={plain}>
      {points.map((p, i) => (
        <i
          key={i}
          className={p.tone === "warn" || i > 0 ? "mira-y" : "mira-o"}
          style={{ flex: Number(p.y) || 1 }}
        >
          {p.label ?? p.x}
        </i>
      ))}
    </div>
  );
}
