import type { Point } from "../../types";

export function Waterfall({ points, plain }: { points: Point[]; plain: string }) {
  if (points.length === 0) return null;
  const nums = points.map(p => Number(p.y) || 0);
  const baseY = 142;
  const topY = 24;
  const usableH = baseY - topY;

  // Compute waterfall cumulative heights for drawing only.
  const first = nums[0] ?? 0;
  const last = nums[nums.length - 1] ?? first;
  const totalSpan = Math.max(Math.abs(last), Math.abs(first), 1);
  // Scale so the baseline bar is visible and the final bar reaches topY when positive.
  const minBar = 26;
  const scale = (usableH - minBar) / Math.max(Math.abs(last - first), 1);

  let running = 0;
  const rects = points.map((p, i) => {
    const val = nums[i];
    const x = 8 + i * 100;
    const cx = x + 42;
    let y = baseY - minBar;
    let height = minBar;
    let fill = "var(--mira-ln2)";

    if (i === 0) {
      height = minBar;
      y = baseY - height;
      running = val;
      fill = "var(--mira-ln2)";
    } else if (i === points.length - 1) {
      height = Math.min(usableH, minBar + Math.abs(val - first) * scale);
      y = baseY - height;
      fill = "var(--mira-tx)";
    } else {
      const prevTop = baseY - (minBar + Math.max(0, running - first) * scale);
      const deltaH = Math.max(8, Math.abs(val) * scale);
      if (val >= 0) {
        height = deltaH;
        y = prevTop - deltaH;
        running += val;
        fill = i === 1 ? "var(--mira-gold)" : "var(--mira-ac)";
      } else {
        height = deltaH;
        y = prevTop;
        running += val;
        fill = "var(--mira-ng)";
      }
    }
    void totalSpan;
    return {
      x,
      cx,
      y: Math.round(y),
      height: Math.round(height),
      fill,
      label: p.x,
      amount: p.amount ?? p.y,
    };
  });

  return (
    <svg className="mira-wf" viewBox="0 0 400 172" role="img" aria-label={plain}>
      {rects.map((r, i) => (
        <g key={i}>
          <rect x={r.x} width="84" rx="6" y={r.y} height={r.height} fill={r.fill}></rect>
          <text className="mira-v" textAnchor="middle" x={r.cx} y={r.y - 7}>
            {r.amount}
          </text>
          <text textAnchor="middle" x={r.cx} y="164">
            {r.label}
          </text>
        </g>
      ))}
    </svg>
  );
}
