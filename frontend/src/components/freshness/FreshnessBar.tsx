import { useState } from "react";
import { AlertTriangle, X } from "lucide-react";
import { formatDate } from "@/lib/format";
import { barDismissed, barModel, dismissBar } from "@/lib/freshness/format";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { FreshnessRow } from "@/lib/freshness/types";
import styles from "./freshness.module.css";

export interface FreshnessBarProps {
  rows: FreshnessRow[];
  userId: string;
  onUpdate: (memberId: string) => void;
  onOpenFamily: () => void;
}

function joinNames(names: string[]): string {
  if (names.length <= 1) return names[0] ?? "";
  if (names.length === 2) return `${names[0]} and ${names[1]}`;
  return `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;
}

export function FreshnessBar({ rows, userId, onUpdate, onOpenFamily }: FreshnessBarProps) {
  const [dismissed, setDismissed] = useState(() => barDismissed(userId, Date.now()));
  const model = barModel(rows);

  if (!model || dismissed) {
    return null;
  }

  const single = model.rows.length === 1;
  const firstRow = model.rows[0];
  const formattedLastDate = firstRow.last_date ? formatDate(firstRow.last_date).replace(/^0(\d)/, "$1") : null;

  return (
    <div role="status" data-testid="mf-fr-bar" className={styles.bar}>
      <AlertTriangle size={16} aria-hidden="true" className={styles.barIcon} />
      <span className={styles.barText}>
        {single ? (
          <>
            <b>{FR.barOne(model.names[0])}</b>{" "}
            {formattedLastDate && <span>{FR.barLast(formattedLastDate, firstRow.days ?? 0)}</span>}{" "}
            <button
              type="button"
              data-testid="mf-fr-bar-link"
              data-clickable="true"
              data-effect="update-outdated-member"
              className={styles.lnkBtn}
              onClick={() => onUpdate(firstRow.member_id)}
            >
              {FR.barLink(model.names[0])}
            </button>
          </>
        ) : (
          <>
            <span>{FR.barMany(joinNames(model.names))}</span>{" "}
            <button
              type="button"
              data-testid="mf-fr-bar-link"
              data-clickable="true"
              data-effect="open-family-members"
              className={styles.lnkBtn}
              onClick={onOpenFamily}
            >
              {FR.barManyLink}
            </button>
          </>
        )}
      </span>
      <button
        type="button"
        data-testid="mf-fr-bar-dismiss"
        data-clickable="true"
        data-effect="dismiss-freshness-bar"
        aria-label={FR.dismiss}
        className={styles.barDismiss}
        onClick={() => {
          dismissBar(userId, Date.now());
          setDismissed(true);
        }}
      >
        <X size={16} aria-hidden="true" />
      </button>
    </div>
  );
}
