import { compareDecimalStrings } from "../../../lib/decimal";
import { formatCompactRupees, formatPercent } from "../../../lib/format";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { heatAlpha, isUnavailable } from "./xrayLogic";
import type { XrayFund } from "./xrayTypes";

export interface XrayFundCardsProps {
  funds: XrayFund[];
  memberName: string | null;
  selectedFundId: string | null;
  onSelectFund: (schemeId: string) => void;
}

function stripCellBackground(delta: string | null): string {
  if (delta === null || compareDecimalStrings(delta, "0") === 0) {
    return "var(--ui-row-hover)";
  }
  const pct = heatAlpha(delta) * 100;
  const color = delta.startsWith("-") ? "var(--warn)" : "var(--pos)";
  return `color-mix(in srgb, ${color} ${pct}%, transparent)`;
}

export function XrayFundCards({ funds, memberName, selectedFundId, onSelectFund }: XrayFundCardsProps) {
  return (
    <div data-testid="mf-xr-cards" className={styles.grid3}>
      {funds.map(fund => {
        const selected = fund.scheme_id === selectedFundId;
        const unavailable = isUnavailable(fund);
        const shareTemplate = memberName ? copy.cardShareMember : copy.cardShare;
        const shareText = shareTemplate
          .replace("{value}", formatCompactRupees(fund.value))
          .replace("{pct}%", formatPercent(fund.share_pct, { digits: 0 }))
          .replace("{name}", memberName ?? "");

        return (
          <button
            key={fund.scheme_id}
            type="button"
            data-testid={`mf-xr-card-${fund.rank}`}
            data-clickable
            data-effect="select"
            aria-pressed={selected}
            data-selected={selected ? "true" : "false"}
            className={`${styles.cd} ${styles.fundCard} ${selected ? styles.fundCardSelected : ""}`}
            style={unavailable ? { opacity: 0.72 } : undefined}
            onClick={() => onSelectFund(fund.scheme_id)}
          >
            <div className={styles.fb}>
              <span className={`${styles.xs} ${styles.mu} ${styles.b6}`}>
                {copy.cardKicker.replace("{n}", String(fund.rank))}
              </span>
              {!unavailable && fund.sector_strip.length > 0 && (
                <span data-testid="mf-xr-card-strip" className={styles.strip}>
                  {fund.sector_strip.map(cell => (
                    <span
                      key={cell.sector}
                      title={cell.sector}
                      className={styles.stripCell}
                      style={{ background: stripCellBackground(cell.delta) }}
                    />
                  ))}
                </span>
              )}
            </div>
            <div className={styles.b6} style={{ marginTop: 4 }}>
              {fund.name}
            </div>
            <div className={`${styles.sm} ${styles.bd} ${styles.num}`}>{shareText}</div>
            <div className={styles.fundCardFoot}>
              {fund.state === "holdings_not_available" ? (
                <span className={`${styles.xs} ${styles.mu}`}>{copy.cardUnavailable}</span>
              ) : fund.state === "one_month" ? (
                <span className={`${styles.xs} ${styles.mu}`}>{copy.cardOneMonth}</span>
              ) : fund.state === "no_changes" ? (
                <span className={`${styles.xs} ${styles.mu}`}>{copy.cardNoChanges}</span>
              ) : (
                <span className={styles.xs}>
                  <b className={styles.pos}>{copy.cardNew.replace("{n}", String(fund.counts.new))}</b>{" "}
                  <span className={styles.mu}>·</span>{" "}
                  <b className={styles.wrn}>{copy.cardExited.replace("{n}", String(fund.counts.exited))}</b>{" "}
                  <span className={styles.mu}>·</span>{" "}
                  <span className={styles.bd}>{copy.cardMoved.replace("{n}", String(fund.counts.moved))}</span>
                </span>
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
}
