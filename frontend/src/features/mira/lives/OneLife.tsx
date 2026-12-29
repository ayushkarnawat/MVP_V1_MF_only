import { BoldText } from "../BoldText";
import { MIRA_COPY } from "../copy";
import type { Lang } from "../types";
import type { LivesOneLifeView } from "../uiTypes";
import { maskMoney } from "./mask";

export interface OneLifeProps {
  oneLife?: LivesOneLifeView | null;
  hidden?: boolean;
  language?: Lang;
}

/** `targetY` comes only from the approved pictures, whose points are already in drawing units. */
function toSparkPath(life: LivesOneLifeView): { pathD: string; targetY: string | null } {
  const draw = (at: string[]) => at.map((xy, i) => `${i === 0 ? "M" : "L"}${xy}`).join("");
  if (life.targetY) return { pathD: draw(life.points.map(p => `${p.x} ${p.y}`)), targetY: life.targetY };
  const ys = life.points.map(p => Number(p.y) || 0);
  const target = life.target == null ? null : Number(life.target);
  const top = Math.max(1, ...ys, target ?? 0);
  const toY = (v: number) => (84 - (Math.max(0, v) / top) * 74).toFixed(1);
  return {
    pathD: draw(ys.map((y, i) => `${((i / Math.max(1, ys.length - 1)) * 380 + 4).toFixed(1)} ${toY(y)}`)),
    targetY: target === null ? null : toY(target),
  };
}

export function OneLife({ oneLife = null, hidden = false, language = "en" }: OneLifeProps) {
  const copy = MIRA_COPY[language];
  const { pathD, targetY } = oneLife ? toSparkPath(oneLife) : { pathD: "", targetY: null };

  return (
    <div className="mira-res" id="mira-lr" aria-live="polite">
      {!oneLife ? (
        <p>{copy.livesPickDot}</p>
      ) : (
        <>
          <p>
            <BoldText text={maskMoney(oneLife.lead, hidden)} />
          </p>
          <div className="mira-big mira-sm2">{maskMoney(oneLife.big, hidden)}</div>
          <svg viewBox="0 0 388 90" className="mira-spk" role="img" aria-label={copy.livesSparkAriaLabel}>
            {targetY && <line x1="4" x2="384" y1={targetY} y2={targetY} stroke="var(--mira-ts)" strokeDasharray="4 4" />}
            <path d={pathD} fill="none" stroke="var(--mira-ac)" strokeWidth="2.5" />
          </svg>
          {oneLife.tail ? (
            <p>
              <BoldText text={maskMoney(oneLife.tail, hidden)} />
            </p>
          ) : null}
        </>
      )}
    </div>
  );
}
