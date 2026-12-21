import { formatDate, formatPercent, formatRupees } from "../../lib/format";
import { journalCopy as copy } from "./journalCopy";
import styles from "./journalExtras.module.css";
import type { JsonValue } from "./types";

export interface FundSnapshotBlockProps {
  snapshot: Record<string, JsonValue>;
  testId?: string;
}

function formatUnits(raw: JsonValue | undefined): string {
  if (typeof raw !== "string" && typeof raw !== "number") return "—";
  const s = String(raw).trim();
  const match = s.match(/^([+-]?)(\d+)(?:\.(\d+))?$/);
  if (!match) return "—";
  const sign = match[1] === "-" ? "-" : "";
  const intStr = match[2];
  const fracStr = match[3];
  const grouped =
    intStr.length <= 3
      ? intStr
      : intStr.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + intStr.slice(-3);
  return fracStr !== undefined ? `${sign}${grouped}.${fracStr}` : `${sign}${grouped}`;
}

export function FundSnapshotBlock({ snapshot, testId = "mf-02-fund-block" }: FundSnapshotBlockProps) {
  const capturedOn = typeof snapshot.captured_on === "string" ? snapshot.captured_on : "";
  const navRaw = typeof snapshot.nav === "string" ? snapshot.nav : "";
  const valueRaw = typeof snapshot.value === "string" ? snapshot.value : undefined;
  const navChangeRaw = typeof snapshot.nav_change_pct === "string" ? snapshot.nav_change_pct : undefined;

  const formattedDate = formatDate(capturedOn).toUpperCase();
  const navDisplay = navRaw ? `₹${navRaw}` : "—";
  const valueDisplay = formatRupees(valueRaw);
  const unitsDisplay = formatUnits(snapshot.units);
  const sinceThenPct = formatPercent(navChangeRaw, { signed: true });
  const isNeg = typeof navChangeRaw === "string" && navChangeRaw.trim().startsWith("-");

  return (
    <div className={styles.snapshotBlock} data-testid={testId}>
      <div className={styles.snapshotHeader}>
        <span className={styles.snapshotHeading}>{copy.snapshotHeading(formattedDate)}</span>
        <span className={styles.snapshotCaptured}>{copy.captured}</span>
      </div>
      <div className={styles.snapshotGrid}>
        <div className={styles.snapshotCell}>
          <span className={styles.snapshotLabel}>{copy.nav}</span>
          <span className={styles.snapshotValue}>{navDisplay}</span>
        </div>
        <div className={styles.snapshotCell}>
          <span className={styles.snapshotLabel}>{copy.yourValue}</span>
          <span className={styles.snapshotValue}>{valueDisplay}</span>
        </div>
        <div className={styles.snapshotCell}>
          <span className={styles.snapshotLabel}>{copy.units}</span>
          <span className={styles.snapshotValue}>{unitsDisplay}</span>
        </div>
        <div className={styles.snapshotCell}>
          <span className={styles.snapshotLabel}>{copy.sinceThen}</span>
          <span
            className={`${styles.snapshotValue} ${
              navChangeRaw ? (isNeg ? styles.snapshotNegative : styles.snapshotPositive) : ""
            }`}
          >
            {navChangeRaw ? `${copy.nav} ${sinceThenPct}` : "—"}
          </span>
        </div>
      </div>
    </div>
  );
}
