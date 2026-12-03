import { Info } from "lucide-react";
import { formatPercent } from "../../../lib/format";
import { paths } from "../../../shell/nav/paths";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import { barWidthPct, monthShort } from "./xrayLogic";
import type { FundXray } from "./xrayTypes";

export interface XrayExposureTableProps {
  exposure: FundXray["exposure"];
  pair: FundXray["pair"];
}

function formatCausedBy(causedBy: FundXray["exposure"]["rows"][number]["caused_by"]): string {
  return causedBy
    .map(item => {
      if (item.flag === "new") return `${item.fund_name} ${copy.causedByNew}`;
      if (item.flag === "exited") return `${item.fund_name} ${copy.causedByExited}`;
      return item.fund_name;
    })
    .join(", ");
}

export function XrayExposureTable({ exposure, pair }: XrayExposureTableProps) {
  const prevMonth = pair.previous_month ? monthShort(pair.previous_month) : "";
  const curMonth = pair.current_month ? monthShort(pair.current_month) : "";
  const [noteLead, noteTail] = copy.exposureNote.split(copy.acrossPortfolio);

  return (
    <>
      <div className={styles.cd} style={{ padding: "8px 20px" }}>
        <table data-testid="mf-xr-exposure-table" className={styles.table}>
          <thead>
            <tr>
              <th>{copy.stockHead}</th>
              <th>{copy.sectorHead}</th>
              <th className={styles.r}>{copy.exposureBeforeHead.replace("{month}", prevMonth)}</th>
              <th className={styles.r}>{copy.monthHead.replace("{month}", curMonth)}</th>
              <th style={{ width: 220 }}>{copy.changeHead}</th>
              <th>{copy.causedByHead}</th>
            </tr>
          </thead>
          <tbody>
            {exposure.rows.map(row => {
              const isDown = row.delta.startsWith("-");
              const width = `${barWidthPct(row.delta, 125)}%`;
              return (
                <tr key={row.name}>
                  <td className={styles.b6}>{row.name}</td>
                  <td className={styles.bd}>{row.sector}</td>
                  <td className={`${styles.r} ${styles.num} ${styles.bd}`}>{formatPercent(row.before)}</td>
                  <td className={`${styles.r} ${styles.num} ${styles.b6}`}>{formatPercent(row.after)}</td>
                  <td>
                    <div className={styles.f} style={{ gap: 8 }}>
                      <div style={{ flex: 1, position: "relative", height: 12 }}>
                        <div
                          style={{
                            position: "absolute",
                            left: "50%",
                            top: -2,
                            bottom: -2,
                            width: 1,
                            background: "var(--shell-border-input)",
                          }}
                        />
                        <div
                          data-testid="mf-xr-bar"
                          data-direction={isDown ? "down" : "up"}
                          style={{
                            position: "absolute",
                            top: 1,
                            height: 10,
                            borderRadius: 3,
                            ...(isDown
                              ? { right: "50%", background: "var(--c6)" }
                              : { left: "50%", background: "var(--c1)" }),
                            width,
                          }}
                        />
                      </div>
                      <span className={`${styles.sm} ${styles.num}`} style={{ width: 52, textAlign: "right" }}>
                        {formatPercent(row.delta, { signed: true })}
                      </span>
                    </div>
                  </td>
                  <td className={`${styles.sm} ${styles.bd}`}>{formatCausedBy(row.caused_by)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className={`${styles.ban} ${styles.banI}`} style={{ marginTop: 16 }}>
        <Info size={16} aria-hidden="true" />
        <span>
          {noteLead}
          <a className={styles.lnk} href={`${paths.mutualFunds.holdings()}?view=across`}>
            {copy.acrossPortfolio}
          </a>
          {noteTail}
        </span>
      </div>
    </>
  );
}
