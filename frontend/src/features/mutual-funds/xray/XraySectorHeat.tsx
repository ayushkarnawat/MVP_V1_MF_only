import { useEffect } from "react";
import { formatPercent } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { heatAlpha, monthLong, monthShort } from "./xrayLogic";
import type { XrayChangeKind, XrayFund } from "./xrayTypes";

export interface XraySectorHeatProps {
  fund: XrayFund;
  sectorFocus: boolean;
  onSectorFocusChange: (focus: boolean) => void;
}

const MONTH_WORDS = ["", "one", "two", "three", "four", "five", "six"];
const FULL_MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

function formatCellValue(cell: string | null): string {
  if (cell === null) return "—";
  if (cell === "0.0" || cell === "0") return "0.0";
  if (cell.startsWith("-")) return cell;
  return `+${cell.replace(/^\+/, "")}`;
}

function cellBackground(cell: string | null): string | undefined {
  if (cell === null) return undefined;
  const pct = heatAlpha(cell) * 100;
  const color = cell.startsWith("-") ? "var(--c6)" : "var(--c1)";
  return `color-mix(in srgb, ${color} ${pct}%, transparent)`;
}

function formatBehindMove(items: { name: string; delta: string; kind: XrayChangeKind }[]): string {
  return items
    .map(item => {
      if (item.kind === "new") return `${item.name} new, ${item.delta.replace(/^\+/, "")}`;
      if (item.kind === "exited") return `${item.name} exited`;
      if (item.delta.startsWith("-")) return `${item.name} −${item.delta.slice(1)}`;
      return `${item.name} +${item.delta.replace(/^\+/, "")}`;
    })
    .join(", ");
}

function steadyStartMonth(endIso: string, months: number): string {
  const endMonthNum = Number(endIso.slice(5, 7));
  const idx = ((endMonthNum - 1 - months) % 12 + 12) % 12;
  return FULL_MONTHS[idx] ?? "";
}

export function XraySectorHeat({ fund, sectorFocus, onSectorFocusChange }: XraySectorHeatProps) {
  const printMode = usePrintMode();

  useEffect(() => {
    if (printMode || !sectorFocus) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onSectorFocusChange(false);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [printMode, sectorFocus, onSectorFocusChange]);

  const { months, rows } = fund.sector_table;
  if (rows.length === 0) return null;

  const focusCardStyle = sectorFocus
    ? { borderColor: "var(--shell-accent)", boxShadow: "0 0 0 3px var(--pos-bg)" }
    : undefined;

  return (
    <>
      <div
        className={styles.cd}
        style={{ marginTop: sectorFocus ? 0 : 16, padding: "16px 20px", ...focusCardStyle }}
      >
        <div className={styles.fb} style={{ marginBottom: 10 }}>
          <div>
            <div className={styles.h3}>{copy.sectorTitle}</div>
            <div className={`${styles.xs} ${styles.mu}`} style={{ marginTop: 2 }}>
              {copy.sectorSub}
            </div>
          </div>
          {sectorFocus && <span className={`${styles.sm} ${styles.mu}`}>{copy.sectorHover}</span>}
        </div>
        <table
          data-testid="mf-xr-heat"
          className={
            printMode
              ? `${styles.table} ${styles.heat} ${styles.tablePrint} w-full table-fixed`
              : `${styles.table} ${styles.heat}`
          }
        >
          <thead>
            <tr>
              <th style={printMode ? { width: "32%" } : undefined}>{copy.sectorHead}</th>
              <th className={styles.r} style={printMode ? { width: "16%" } : undefined}>{copy.weightNowHead}</th>
              {months.map(m => (
                <th key={m} className={styles.c} style={printMode ? { width: "13%" } : undefined}>
                  {monthShort(m)}
                </th>
              ))}
              {sectorFocus && (
                <th>{copy.behindMoveHead.replace("{month}", monthLong(months[3]))}</th>
              )}
            </tr>
          </thead>
          <tbody>
            {rows.map(row => (
              <tr key={row.sector}>
                <td className={styles.b6}>{row.sector}</td>
                <td className={`${styles.r} ${styles.bd}`}>{formatPercent(row.weight_now)}</td>
                {row.cells.map((cell, idx) => (
                  <td key={months[idx]} className={styles.heatCell}>
                    {printMode ? (
                      <span
                        data-testid="mf-xr-heat-cell"
                        className={styles.heatBtn}
                        style={{ background: cellBackground(cell), cursor: "default" }}
                      >
                        {formatCellValue(cell)}
                      </span>
                    ) : (
                      <button
                        type="button"
                        data-testid="mf-xr-heat-cell"
                        data-clickable
                        data-effect="expand"
                        aria-expanded={sectorFocus}
                        className={styles.heatBtn}
                        style={{ background: cellBackground(cell) }}
                        onClick={() => onSectorFocusChange(!sectorFocus)}
                      >
                        {formatCellValue(cell)}
                      </button>
                    )}
                  </td>
                ))}
                {sectorFocus && (
                  <td className={`${styles.sm} ${styles.bd}`}>
                    {formatBehindMove(row.behind_move)}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {sectorFocus && (fund.trends.steady || fund.trends.newest) && (
        <div className={styles.trendsGrid}>
          {fund.trends.steady && (
            <div data-testid="mf-xr-trend-steady" className={styles.cd}>
              <div className={styles.h3}>{copy.trendSteadyTitle}</div>
              <div className={styles.sm} style={{ marginTop: 6 }}>
                {copy.trendSteady
                  .replace("{sector}", fund.trends.steady.sector)
                  .replace("{direction}", fund.trends.steady.direction === "fell" ? "fallen" : "risen")
                  .replace("{n}", MONTH_WORDS[fund.trends.steady.months] ?? String(fund.trends.steady.months))
                  .replace("{from}", formatPercent(fund.trends.steady.from_weight))
                  .replace("{month}", steadyStartMonth(months[3], fund.trends.steady.months))
                  .replace("{to}", formatPercent(fund.trends.steady.to_weight))}
              </div>
            </div>
          )}
          {fund.trends.newest && (
            <div data-testid="mf-xr-trend-newest" className={styles.cd}>
              <div className={styles.h3}>{copy.trendNewestTitle}</div>
              <div className={styles.sm} style={{ marginTop: 6 }}>
                {copy.trendNewest
                  .replace("{sector}", fund.trends.newest.sector)
                  .replace("{a}", formatPercent(fund.trends.newest.from_weight))
                  .replace("{b}", formatPercent(fund.trends.newest.to_weight))
                  .replace("{stock}", fund.trends.newest.top_stock ?? "")}
              </div>
            </div>
          )}
        </div>
      )}
    </>
  );
}
