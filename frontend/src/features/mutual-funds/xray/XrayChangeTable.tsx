import { Plus } from "lucide-react";
import { NoteThisButton } from "../../../components/journal/NoteThisButton";
import { formatDate, formatPercent } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import { paths } from "../../../shell/nav/paths";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { monthShort } from "./xrayLogic";
import type { XrayChangeKind, XrayChangeRow, XrayThresholds } from "./xrayTypes";

export interface XrayChangeTableProps {
  rows: XrayChangeRow[];
  thresholds: XrayThresholds;
  previousMonth: string | null;
  currentMonth: string | null;
  unchangedCount: number;
  totalHoldings: number;
  schemeId: string;
}

const KIND_CHIP: Record<XrayChangeKind, { label: string; cls: string }> = {
  new: { label: copy.kindNew, cls: styles.kPos },
  increased: { label: copy.kindIncreased, cls: styles.kPos },
  decreased: { label: copy.kindDecreased, cls: styles.kW },
  exited: { label: copy.kindExited, cls: styles.kW },
  renamed: { label: copy.kindRenamed, cls: styles.kI },
  demerger: { label: copy.kindDemerger, cls: styles.kI },
};

function rowNote(row: XrayChangeRow, allRows: XrayChangeRow[]): string | null {
  if (row.kind === "renamed" && row.was_name) {
    return copy.renameNote.replace("{old}", row.was_name);
  }
  if (row.kind === "demerger") {
    if (row.previous !== null && row.demerger_to.length > 0) {
      const children = row.demerger_to.map(isin => allRows.find(r => r.isin === isin)?.name ?? isin);
      return copy.demergerParentNote
        .replace("{date}", formatDate(row.effective))
        .replace("{a}", children[0] ?? "")
        .replace("{b}", children[1] ?? "");
    }
    if (row.demerger_from) {
      const parent = allRows.find(r => r.isin === row.demerger_from)?.name ?? row.demerger_from;
      return copy.demergerChildNote.replace("{parent}", parent);
    }
  }
  return null;
}

export function XrayChangeTable({
  rows,
  thresholds,
  previousMonth,
  currentMonth,
  unchangedCount,
  totalHoldings,
  schemeId,
}: XrayChangeTableProps) {
  const printMode = usePrintMode();
  const prevLabel = previousMonth ? copy.monthHead.replace("{month}", monthShort(previousMonth)) : "";
  const curLabel = currentMonth ? copy.monthHead.replace("{month}", monthShort(currentMonth)) : "";

  return (
    <div className={styles.cd} style={{ padding: "8px 20px" }}>
      <div className={styles.fb} style={{ padding: "10px 0 4px" }}>
        <span className={styles.h3}>{copy.changedTitle}</span>
        <span className={`${styles.xs} ${styles.mu}`}>
          {copy.changedNote
            .replace("{change}", thresholds.change_pct)
            .replace("{highlight}", thresholds.highlight_pct)}
        </span>
      </div>
      <table
        data-testid="mf-xr-change-table"
        className={printMode ? `${styles.table} ${styles.tablePrint} w-full table-fixed` : styles.table}
      >
        <thead>
          <tr>
            <th style={printMode ? { width: "26%" } : undefined}>{copy.stockHead}</th>
            <th style={printMode ? { width: "22%" } : undefined}>{copy.sectorHead}</th>
            <th className={styles.r} style={printMode ? { width: "14%" } : undefined}>{prevLabel}</th>
            <th className={styles.r} style={printMode ? { width: "14%" } : undefined}>{curLabel}</th>
            <th style={printMode ? { width: "24%" } : undefined}>{copy.changeHead}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => {
            const isLinked = row.kind === "demerger" || row.kind === "renamed";
            const note = rowNote(row, rows);
            const chip = KIND_CHIP[row.kind];
            return (
              <tr
                key={`${row.key}-${row.kind}`}
                data-testid="mf-xr-change-row"
                style={isLinked ? { background: "var(--info-bg)" } : undefined}
              >
                <td className={styles.b6}>
                  {row.highlighted && (
                    <span
                      data-testid="mf-xr-spark"
                      className={styles.pos}
                      style={{ display: "inline-flex", verticalAlign: "middle", marginRight: 4 }}
                    >
                      <Plus size={12} aria-hidden="true" />
                    </span>
                  )}
                  {row.name}
                  {note && (
                    <div className={`${styles.xs} ${styles.mu}`} style={{ fontWeight: 400, marginTop: 2 }}>
                      {note}
                    </div>
                  )}
                </td>
                <td className={styles.bd}>{row.sector}</td>
                <td className={`${styles.r} ${styles.num} ${styles.bd}`}>
                  {row.previous !== null ? formatPercent(row.previous) : "—"}
                </td>
                <td className={`${styles.r} ${styles.num}`}>
                  {row.current !== null ? formatPercent(row.current) : "—"}
                </td>
                <td>
                  <div style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span className={`${styles.chip} ${chip.cls}`}>{chip.label}</span>
                    {!printMode && (
                      <NoteThisButton
                        prefill={{
                          source: "xray",
                          links: [
                            { kind: "scheme", targetId: schemeId, label: schemeId },
                            { kind: "stock", targetId: row.isin ?? row.key, label: row.name },
                          ],
                        }}
                      />
                    )}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {(unchangedCount > 0 || totalHoldings > 0) && (
        <div className={`${styles.xs} ${styles.mu}`} style={{ padding: "10px 0" }}>
          {copy.moreHoldings
            .replace("{n}", String(unchangedCount))
            .replace("{threshold}", thresholds.change_pct)}
          {!printMode && (
            <>
              {" · "}
              <a data-testid="mf-xr-more-link" className={styles.lnk} href={paths.mutualFunds.fund(schemeId)}>
                {copy.seeAll.replace("{n}", String(totalHoldings))}
              </a>
            </>
          )}
        </div>
      )}
    </div>
  );
}
