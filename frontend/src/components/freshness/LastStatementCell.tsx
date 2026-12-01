import { formatDate } from "@/lib/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { FreshnessRow } from "@/lib/freshness/types";
import styles from "./freshness.module.css";

export interface LastStatementCellProps {
  row: FreshnessRow;
  onUpdate: (memberId: string) => void;
}

export function LastStatementCell({ row, onUpdate }: LastStatementCellProps) {
  const isDue = row.status === "due_soon" || row.status === "outdated";
  const hasStatement = row.status !== "no_statements" && row.last_date !== null;
  const formattedDate = hasStatement && row.last_date
    ? formatDate(row.last_date).replace(/^0(\d)/, "$1")
    : null;

  const ageLabel = row.days === 1 ? FR.oneDay : FR.days(row.days ?? 0);

  return (
    <div className={styles.lastStatementCell}>
      <span
        data-testid={`mf-fr-last-statement-${row.member_id}`}
        className={styles.lastStatementDate}
      >
        {formattedDate ? (
          <>
            {formattedDate}
            {row.status === "due_soon" && (
              <>
                {" "}
                <span className={`${styles.xs} ${styles.wrn} ${styles.b6}`}>
                  {`· ${FR.soon}`}
                </span>
              </>
            )}
            {row.status === "outdated" && (
              <>
                {" "}
                <span className={`${styles.xs} ${styles.wrn} ${styles.b6}`}>
                  {`· ${ageLabel} old`}
                </span>
              </>
            )}
          </>
        ) : (
          <span className={styles.mu}>{FR.noStatement}</span>
        )}
      </span>

      <button
        type="button"
        data-testid={`mf-fr-update-${row.member_id}`}
        data-clickable="true"
        data-effect={isDue ? "update-outdated-member" : "add-statement"}
        className={`${styles.btn} ${isDue ? styles.btnPrimary : styles.btnOutline} ${styles.btnSm}`}
        onClick={() => onUpdate(row.member_id)}
      >
        {isDue ? FR.update : FR.addStatement}
      </button>
    </div>
  );
}
