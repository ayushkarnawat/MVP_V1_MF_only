import { Fragment } from "react";
import type { Point } from "../../types";

const BASE = 142;    // the line the first and last bar stand on
const LOWEST = 26;   // height of a bar at the lowest total
const ROOM = 92;     // height between the lowest and the highest total

/** First and last point are totals, the ones between are changes. Heights are for drawing only; figures come as text. */
export function Waterfall({ points, plain }: { points: Point[]; plain: string }) {
  const amounts = points.map(p => Number(p.y) || 0);
  const last = points.length - 1;
  // The total after each step.
  const totals: number[] = [];
  amounts.forEach((amount, i) => totals.push(i === 0 || i === last ? amount : totals[i - 1] + amount));
  const low = Math.min(...totals);
  const scale = ROOM / (Math.max(...totals) - low || 1);
  const top = (total: number) => BASE - LOWEST - (total - low) * scale;

  return (
    <svg className="mira-wf" viewBox="0 0 400 172" role="img" aria-label={plain}>
      {points.map((p, i) => {
        const whole = i === 0 || i === last;
        const y = Math.round(whole ? top(totals[i]) : Math.min(top(totals[i - 1]), top(totals[i])));
        const height = whole ? BASE - y : Math.max(2, Math.round(Math.abs(amounts[i]) * scale));
        const fill = i === 0 ? "var(--mira-ln2)" : i === last ? "var(--mira-tx)"
          : amounts[i] < 0 ? "var(--mira-ng)" : i === 1 ? "var(--mira-gold)" : "var(--mira-ac)";
        const middle = 50 + i * 100;
        return (
          <Fragment key={i}>
            <rect x={middle - 42} width="84" rx="6" y={y} height={height} fill={fill}></rect>
            <text className="mira-v" textAnchor="middle" x={middle} y={y - 7}>{p.amount ?? p.y}</text>
            <text textAnchor="middle" x={middle} y="164">{p.x}</text>
          </Fragment>
        );
      })}
    </svg>
  );
}
