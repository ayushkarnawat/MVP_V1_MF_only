import { formatPercent } from "../../../lib/format";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { barWidthPct, monthShort } from "./xrayLogic";
import type { XrayChangeRow } from "./xrayTypes";

export interface XrayBarsProps {
  bars: XrayChangeRow[];
  previousMonth: string | null;
  currentMonth: string | null;
}

export function XrayBars({ bars, previousMonth, currentMonth }: XrayBarsProps) {
  const prev = previousMonth ? monthShort(previousMonth) : "";
  const cur = currentMonth ? monthShort(currentMonth) : "";

  return (
    <div data-testid="mf-xr-bars" className={styles.cd}>
      <div className={styles.h3} style={{ marginBottom: 4 }}>
        {copy.barsTitle}
      </div>
      <div className={`${styles.xs} ${styles.mu}`} style={{ marginBottom: 14 }}>
        {copy.barsSub.replace("{previous}", prev).replace("{current}", cur)}
      </div>
      {bars.map(row => {
        const isDown = row.delta.startsWith("-");
        const width = `${barWidthPct(row.delta, 25)}%`;
        return (
          <div key={row.key} className={styles.f} style={{ gap: 0, marginBottom: 9 }}>
            <span className={styles.sm} style={{ width: 150 }}>
              {row.name}
            </span>
            <div style={{ flex: 1, position: "relative", height: 16 }}>
              <div
                style={{
                  position: "absolute",
                  left: "50%",
                  top: -3,
                  bottom: -3,
                  width: 1,
                  background: "var(--shell-border-input)",
                }}
              />
              <div
                data-testid="mf-xr-bar"
                data-direction={isDown ? "down" : "up"}
                style={{
                  position: "absolute",
                  top: 2,
                  height: 12,
                  borderRadius: 3,
                  ...(isDown
                    ? { right: "50%", background: "var(--c6)" }
                    : { left: "50%", background: "var(--c1)" }),
                  width,
                }}
              />
            </div>
            <span className={`${styles.sm} ${styles.num} ${styles.b6}`} style={{ width: 64, textAlign: "right" }}>
              {formatPercent(row.delta, { signed: true })}
            </span>
          </div>
        );
      })}
      <div className={`${styles.f} ${styles.xs} ${styles.mu}`} style={{ marginTop: 10, gap: 14 }}>
        <span className={styles.f} style={{ gap: 6 }}>
          <span className={styles.dot} style={{ background: "var(--c1)" }} />
          {copy.legendUp}
        </span>
        <span className={styles.f} style={{ gap: 6 }}>
          <span className={styles.dot} style={{ background: "var(--c6)" }} />
          {copy.legendDown}
        </span>
      </div>
      <div className={`${styles.xs} ${styles.mu}`} style={{ marginTop: 6 }}>
        {copy.legendNote}
      </div>
    </div>
  );
}
