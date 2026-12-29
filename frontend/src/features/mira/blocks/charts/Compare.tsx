import type { Point } from "../../types";

export function Compare({ points, plain }: { points: Point[]; plain: string }) {
  const max = Math.max(...points.map(p => Number(p.y) || 0), 1);
  return (
    <div className="mira-hb" role="img" aria-label={plain}>
      {points.map((p, i) => {
        const pct = Math.min(100, Math.max(0, ((Number(p.y) || 0) / max) * 100));
        return (
          <div key={i}>
            <span>{p.x}</span>
            <i>
              <u
                style={{
                  width: `${pct}%`,
                  background: p.tone === "up" ? "var(--mira-ac)" : "var(--mira-gold)",
                }}
              />
            </i>
            <b>{p.amount ?? p.label ?? p.y}</b>
          </div>
        );
      })}
    </div>
  );
}
