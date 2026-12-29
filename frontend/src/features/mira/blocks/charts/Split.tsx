import type { Point } from "../../types";

export function Split({ points, plain }: { points: Point[]; plain: string }) {
  return (
    <div className="mira-alw" role="img" aria-label={plain}>
      {points.map((p, i) => (
        <i
          key={i}
          style={{
            flex: Number(p.y) || 1,
            background: i === 0 ? "var(--mira-ac)" : "#F59E0B",
            color: "#111",
          }}
        >
          {p.label ?? p.x}
        </i>
      ))}
    </div>
  );
}
