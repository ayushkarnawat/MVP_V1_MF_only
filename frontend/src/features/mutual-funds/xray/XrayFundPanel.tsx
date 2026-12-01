import { Calendar, Check, Scan, User } from "lucide-react";
import { formatCompactRupees, formatDate, formatPercent } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import { paths } from "../../../shell/nav/paths";
import { XrayBars } from "./XrayBars";
import { XrayChangeTable } from "./XrayChangeTable";
import styles from "./Xray.module.css";
import { XraySectorHeat } from "./XraySectorHeat";
import * as copy from "./xrayCopy";
import { monthLong, monthShort } from "./xrayLogic";
import type { XrayFund, XrayThresholds } from "./xrayTypes";

export interface XrayFundPanelProps {
  fund: XrayFund;
  thresholds: XrayThresholds;
  sectorFocus: boolean;
  onSectorFocusChange: (focus: boolean) => void;
  otherFunds: XrayFund[];
  onSelectFund: (schemeId: string) => void;
}

function formatSummary(fund: XrayFund, thresholds: XrayThresholds): string {
  if (fund.state === "no_changes") {
    const prev = fund.previous_month ? monthLong(fund.previous_month) : "";
    return copy.summaryQuiet
      .replace("{threshold}", thresholds.change_pct)
      .replace("{n}", String(fund.summary.same_count))
      .replace("{month}", prev);
  }
  if (fund.rows.some(r => r.kind === "demerger" || r.kind === "renamed")) {
    return copy.summaryDemerger
      .replace("{n}", String(fund.summary.added))
      .replace("{m}", String(fund.summary.exited));
  }
  const tpl = fund.summary.added === 1 ? copy.summaryAddedSingular : copy.summaryAdded;
  return tpl
    .replace("{n}", String(fund.summary.added))
    .replace("{m}", String(fund.summary.exited))
    .replace("{name}", fund.summary.biggest_increase?.name ?? "")
    .replace("{x}", fund.summary.biggest_increase?.delta ?? "0");
}

function formatSmallMoves(moves: { name: string; delta: string }[]): string {
  return moves
    .map(m => `${m.name} ${m.delta.startsWith("-") ? `−${m.delta.slice(1)}` : `+${m.delta.replace(/^\+/, "")}`}%`)
    .join(", ");
}

export function XrayFundPanel({
  fund,
  thresholds,
  sectorFocus,
  onSectorFocusChange,
  otherFunds,
  onSelectFund,
}: XrayFundPanelProps) {
  const printMode = usePrintMode();

  if (fund.state === "holdings_not_available") {
    return (
      <div data-testid="mf-xr-unavailable" className={styles.cd} style={{ textAlign: "center", padding: "44px 24px" }}>
        <span
          className={styles.tileIc}
          style={{ background: "var(--ui-row-hover)", color: "var(--ui-text-muted)" }}
        >
          <Scan size={24} aria-hidden="true" />
        </span>
        <div className={styles.h2} style={{ marginTop: 14 }}>
          {copy.unavailableTitle.replace("{fund}", fund.name)}
        </div>
        <div className={`${styles.sm} ${styles.mu}`} style={{ maxWidth: 520, margin: "6px auto 0" }}>
          {fund.reason ?? copy.unavailableBody.replace("{amc}", fund.amc_name)}
        </div>
        {!printMode && otherFunds.length > 0 && (
          <div className={styles.f} style={{ justifyContent: "center", gap: 10, marginTop: 16 }}>
            {otherFunds.map(other => (
              <button
                key={other.scheme_id}
                type="button"
                data-clickable
                data-effect="open"
                className={styles.btnO}
                onClick={() => onSelectFund(other.scheme_id)}
              >
                {copy.openFund.replace("{fund}", other.name)}
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  if (fund.state === "one_month") {
    const curMonth = fund.current_month ? monthLong(fund.current_month) : "";
    const curYear = fund.current_month ? fund.current_month.slice(0, 4) : "";
    const nextMonth = fund.next_month_label ? monthLong(fund.next_month_label) : "";
    return (
      <div data-testid="mf-xr-one-month" className={styles.cd} style={{ textAlign: "center", padding: "44px 24px" }}>
        <span
          className={styles.tileIc}
          style={{ background: "var(--pos-bg)", color: "var(--pos-text)" }}
        >
          <Calendar size={24} aria-hidden="true" />
        </span>
        <div className={styles.h2} style={{ marginTop: 14 }}>
          {copy.oneMonthTitle.replace("{fund}", fund.name)}
        </div>
        <div className={`${styles.sm} ${styles.mu}`} style={{ maxWidth: 520, margin: "6px auto 0" }}>
          {copy.oneMonthBody
            .replace("{month}", curMonth)
            .replace("{year}", curYear)
            .replaceAll("{nextMonth}", nextMonth)}
        </div>
        {!printMode && (
          <div className={styles.f} style={{ justifyContent: "center", gap: 10, marginTop: 16 }}>
            <a className={styles.btnO} href={paths.mutualFunds.fund(fund.scheme_id)}>
              {copy.currentHoldings}
            </a>
          </div>
        )}
      </div>
    );
  }

  const olderMonths = fund.sector_table.months.slice(0, 2);

  return (
    <>
      {!sectorFocus && (
        <div data-testid="mf-xr-panel" className={styles.cd} style={{ padding: "18px 20px" }}>
          <div className={styles.fb} style={{ marginBottom: 12, alignItems: "flex-end" }}>
            <div>
              <div className={styles.f} style={{ gap: 8 }}>
                <span className={styles.h3}>{fund.name}</span>
                <span className={`${styles.chip} ${styles.kM}`}>{fund.category}</span>
                {fund.published_on && (
                  <span className={`${styles.xs} ${styles.mu}`}>
                    {copy.published.replace("{date}", formatDate(fund.published_on))}
                  </span>
                )}
              </div>
              <div data-testid="mf-xr-summary" className={styles.sm} style={{ marginTop: 6 }}>
                {formatSummary(fund, thresholds)}
              </div>
            </div>
            <div data-testid="mf-xr-ribbon" className={styles.f} style={{ gap: 4 }}>
              <span className={`${styles.xs} ${styles.mu}`} style={{ marginRight: 4 }}>
                {copy.compare}
              </span>
              {olderMonths.map(m => (
                <span key={m} className={`${styles.chip} ${styles.kM}`} style={{ opacity: 0.7 }}>
                  {monthShort(m)}
                </span>
              ))}
              {fund.previous_month && (
                <span className={`${styles.chip} ${styles.kPos}`}>{monthShort(fund.previous_month)}</span>
              )}
              <span className={styles.mu}>→</span>
              {fund.current_month && (
                <span className={`${styles.chip} ${styles.kPos}`}>{monthShort(fund.current_month)}</span>
              )}
            </div>
          </div>

          {fund.state === "no_changes" ? (
            <div data-testid="mf-xr-quiet" className={styles.quietRow}>
              <span
                className={styles.tileIc}
                style={{ width: 48, height: 48, borderRadius: 14, background: "var(--pos-bg)", color: "var(--pos-text)" }}
              >
                <Check size={24} aria-hidden="true" />
              </span>
              <div>
                <div className={styles.b6}>{copy.quietTitle.replace("{fund}", fund.name)}</div>
                <div className={`${styles.sm} ${styles.mu}`} style={{ marginTop: 2 }}>
                  {copy.smallMoves.replace("{moves}", formatSmallMoves(fund.summary.small_moves))}
                </div>
              </div>
            </div>
          ) : (
            <div className={styles.panelGrid}>
              <XrayChangeTable
                rows={fund.rows}
                thresholds={thresholds}
                previousMonth={fund.previous_month}
                currentMonth={fund.current_month}
                unchangedCount={fund.unchanged_count}
                totalHoldings={fund.total_holdings}
                schemeId={fund.scheme_id}
              />
              <XrayBars
                bars={fund.bars}
                previousMonth={fund.previous_month}
                currentMonth={fund.current_month}
              />
            </div>
          )}
        </div>
      )}

      {!printMode && (
        <XraySectorHeat
          fund={fund}
          sectorFocus={sectorFocus}
          onSectorFocusChange={onSectorFocusChange}
        />
      )}

      {!sectorFocus && fund.exposure_banner && (
        <div data-testid="mf-xr-banner" className={`${styles.ban} ${styles.banP}`} style={{ marginTop: 16 }}>
          <User size={16} aria-hidden="true" />
          <span>
            {copy.banner
              .replace("{stock}", fund.exposure_banner.stock)
              .replace("{direction}", fund.exposure_banner.direction)
              .replace("{a}", formatPercent(fund.exposure_banner.before))
              .replace("{b}", formatPercent(fund.exposure_banner.after))
              .replace("{value}", formatCompactRupees(fund.exposure_banner.value))
              .replace("{fund}", fund.exposure_banner.fund_name)
              .replace("{w}", formatPercent(fund.exposure_banner.weight))}
          </span>
        </div>
      )}
    </>
  );
}
