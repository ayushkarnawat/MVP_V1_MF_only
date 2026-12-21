import { AlertTriangle } from "lucide-react";
import { FR } from "@/lib/freshness/freshnessCopy";
import type { FreshnessRow } from "@/lib/freshness/types";
import styles from "./freshness.module.css";

export interface FreshnessPillProps {
  rows: FreshnessRow[];
}

function firstName(row: FreshnessRow): string {
  return row.name.trim().split(/\s+/)[0] || row.name;
}

export function FreshnessPill({ rows }: FreshnessPillProps) {
  const outdated = rows.filter((row) => row.status === "outdated");
  if (!outdated.length) {
    return null;
  }

  return (
    <span className={styles.pillGroup}>
      {outdated.map((row) => (
        <span
          key={row.member_id}
          data-testid="mf-fr-pill"
          className={`${styles.chip} ${styles.pillWarn}`}
        >
          <AlertTriangle size={13} aria-hidden="true" />
          {FR.pillOne(firstName(row), row.days ?? 0)}
        </span>
      ))}
    </span>
  );
}
