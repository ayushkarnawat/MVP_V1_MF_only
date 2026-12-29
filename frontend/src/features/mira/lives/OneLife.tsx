import { BoldText } from "../BoldText";
import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";
import type { LivesOneLifeView } from "../uiTypes";

export interface OneLifeProps {
  oneLife?: LivesOneLifeView | null;
  hidden?: boolean;
  language?: Lang;
}

function toSparkPath(points: LivesOneLifeView["points"]): { pathD: string; targetY: string } {
  if (points.length === 0) return { pathD: "", targetY: "10" };
  const isPreScaled = points.every(p => Number(p.x) <= 388 && Number(p.y) <= 90);
  if (isPreScaled) {
    const pathD = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x} ${p.y}`).join("");
    return { pathD, targetY: "10" };
  }
  const ys = points.map(p => Number(p.y) || 0);
  const mx = Math.max(1, ...ys);
  const pathD = points
    .map((p, i) => {
      const x = ((i / Math.max(1, points.length - 1)) * 380 + 4).toFixed(1);
      const y = (84 - ((Number(p.y) || 0) / mx) * 74).toFixed(1);
      return `${i === 0 ? "M" : "L"}${x} ${y}`;
    })
    .join("");
  return { pathD, targetY: "10" };
}

export function OneLife({ oneLife = null, hidden = false, language = "en" }: OneLifeProps) {
  const copy = MIRA_COPY[language];
  const { pathD, targetY } = oneLife ? toSparkPath(oneLife.points) : { pathD: "", targetY: "10" };

  return (
    <div className="mira-res" id="mira-lr" aria-live="polite">
      {!oneLife ? (
        <p>{copy.livesPickDot}</p>
      ) : (
        <>
          <p>
            <BoldText text={oneLife.lead} />
          </p>
          <div className="mira-big mira-sm2">{hidden ? "••••" : oneLife.big}</div>
          <svg viewBox="0 0 388 90" className="mira-spk" role="img" aria-label={copy.livesSparkAriaLabel}>
            <line x1="4" x2="384" y1={oneLife.targetY ?? targetY} y2={oneLife.targetY ?? targetY} stroke="var(--mira-ts)" strokeDasharray="4 4" />
            <path d={pathD} fill="none" stroke="var(--mira-ac)" strokeWidth="2.5" />
          </svg>
          {oneLife.tail ? (
            <p>
              <BoldText text={hidden ? oneLife.tail.replace(/₹[\d.,]+(?:\s*(?:lakh|crore))?/g, "••••") : oneLife.tail} />
            </p>
          ) : null}
        </>
      )}
    </div>
  );
}
