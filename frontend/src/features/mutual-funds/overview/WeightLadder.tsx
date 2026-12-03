import { compareDecimalStrings } from "../../../lib/decimal";
import { usePrintMode } from "../../../lib/printMode";
import { synopsisCopy, synopsisText } from "./synopsisCopy";
import { ladderHeightPx, ladderLinePx, trimPercent } from "./synopsisLogic";
import styles from "./synopsisBand.module.css";

export interface WeightLadderProps {
  weights: string[];
  linePct: string;
}

export function WeightLadder({ weights, linePct }: WeightLadderProps) {
  const printMode = usePrintMode();
  const maxPct = weights.reduce(
    (max, current) => (compareDecimalStrings(current, max) > 0 ? current : max),
    weights[0] ?? "0",
  );
  const lineBottom = ladderLinePx(linePct, maxPct);
  const lineLabel = synopsisText(synopsisCopy.smallThreshold, {
    n: trimPercent(linePct).slice(0, -1),
  });

  return (
    <div>
      <div data-testid="mf-01-ladder" className={styles.ladder}>
        {weights.map((pct, index) => {
          const isAtOrAbove = compareDecimalStrings(pct, linePct) >= 0;
          return (
            <i
              key={`${index}-${pct}`}
              data-testid="mf-01-ladder-bar"
              title={printMode ? undefined : trimPercent(pct)}
              className={styles.ladderBar}
              style={{
                height: `${ladderHeightPx(pct, maxPct)}px`,
                opacity: isAtOrAbove ? 0.85 : 0.35,
              }}
            />
          );
        })}
        <span
          data-testid="mf-01-ladder-line"
          className={styles.ladderLine}
          style={{ bottom: `${lineBottom}px` }}
        />
        <span className={styles.ladderLabel}>{lineLabel}</span>
      </div>
      <div className={styles.ladderCaption}>{synopsisCopy.ladderMeaning}</div>
    </div>
  );
}
