import { ChevronRight } from "lucide-react";
import { Link } from "react-router";
import type { FundXray } from "../xray/xrayTypes";
import styles from "./Holdings.module.css";
import * as copy from "./holdingsViewCopy";
import { byFundRows } from "./holdingsViewLogic";

export interface ByFundTableProps {
  xray: FundXray;
}

export function ByFundTable({ xray }: ByFundTableProps) {
  const rows = byFundRows(xray);

  return (
    <div className={`${styles.cd} ${styles.tableCard}`}>
      <div className={styles.fb}>
        <h3 className={styles.h3}>{copy.tableTitle}</h3>
        <span className={`${styles.xs} ${styles.mu}`}>{copy.tableSubtitle}</span>
      </div>
      <table data-testid="mf-hold-byfund-table" className={styles.table}>
        <thead>
          <tr>
            <th>{copy.fundHead}</th>
            <th className={styles.r}>{copy.valueHead}</th>
            <th>{copy.topHoldingsHead}</th>
            <th className={styles.r}>{copy.holdingsHead}</th>
            <th>{copy.thisMonthHead}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={row.schemeId} data-testid="mf-hold-byfund-row">
              <td className={styles.b6}>{row.name}</td>
              <td className={`${styles.r} ${styles.num}`}>{row.value}</td>
              <td className={`${styles.sm} ${styles.bd}`}>{row.topHoldings}</td>
              <td className={`${styles.r} ${styles.num}`}>{row.holdingsCount}</td>
              <td>
                {row.href ? (
                  <Link
                    to={row.href}
                    data-testid="mf-hold-byfund-changes-link"
                    data-clickable=""
                    data-effect="navigate"
                    className={styles.lnk}
                  >
                    {row.statusText}
                    <ChevronRight size={12} aria-hidden="true" />
                  </Link>
                ) : (
                  <span className={`${styles.xs} ${styles.mu}`}>{row.statusText}</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
