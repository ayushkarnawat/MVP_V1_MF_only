import { Info } from "lucide-react";
import { formatCompactRupees } from "../../../lib/format";
import { usePrintMode } from "../../../lib/printMode";
import type { Load } from "../types";
import { XrayExposureTable } from "./XrayExposureTable";
import { XrayFundCards } from "./XrayFundCards";
import { XrayFundPanel } from "./XrayFundPanel";
import { XrayHero } from "./XrayHero";
import { XrayStates } from "./XrayStates";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import type { FundXray, XrayMode } from "./xrayTypes";

export interface XrayViewProps {
  data: Load<FundXray>;
  selectedFundId: string | null;
  mode: XrayMode;
  sectorFocus: boolean;
  onSelectFund: (schemeId: string) => void;
  onModeChange: (mode: XrayMode) => void;
  onSectorFocusChange: (focus: boolean) => void;
}

export function XrayView({
  data,
  selectedFundId,
  mode,
  sectorFocus,
  onSelectFund,
  onModeChange,
  onSectorFocusChange,
}: XrayViewProps) {
  const printMode = usePrintMode();
  const xray = data.data;

  if (data.status !== "data" || !xray || xray.funds.length === 0) {
    return (
      <div data-testid="mf-xr-view" className={styles.view}>
        <XrayStates data={data} />
        <div data-testid="mf-xr-disclaimer" className={styles.disc}>
          {copy.standardLine}
        </div>
      </div>
    );
  }

  const selectedFund = xray.funds.find(f => f.scheme_id === selectedFundId) ?? xray.funds[0];
  const nextEquityFund = xray.funds[xray.funds.length - 1];
  const skippedText = xray.skipped_debt
    ? copy.skippedDebt
        .replace("{fund}", xray.skipped_debt.name)
        .replace("{value}", formatCompactRupees(xray.skipped_debt.value))
        .replace("{rank}", String(xray.skipped_debt.rank))
        .replace("{nextFund}", nextEquityFund?.name ?? "")
    : null;

  return (
    <div data-testid="mf-xr-view" className={styles.view}>
      {xray.skipped_debt && skippedText && (
        <div data-testid="mf-xr-skipped-note" className={`${styles.ban} ${styles.banI}`} style={{ marginBottom: 12 }}>
          <Info size={16} aria-hidden="true" />
          <span>
            <b>{xray.skipped_debt.name}</b>
            {skippedText.slice(xray.skipped_debt.name.length)}
          </span>
        </div>
      )}

      <XrayHero xray={xray} mode={mode} onModeChange={onModeChange} />

      {printMode ? (
        xray.funds.map((fund, index) => (
          <div
            key={fund.scheme_id}
            data-print-block=""
            data-testid={`mf-xr-print-fund-${index + 1}`}
            style={{ marginBottom: 16 }}
          >
            <XrayFundPanel
              fund={fund}
              thresholds={xray.thresholds}
              sectorFocus={false}
              onSectorFocusChange={onSectorFocusChange}
              otherFunds={xray.funds.filter(f => f.scheme_id !== fund.scheme_id)}
              onSelectFund={onSelectFund}
            />
          </div>
        ))
      ) : (
        <>
          <XrayFundCards
            funds={xray.funds}
            memberName={xray.scope === "member" ? xray.member_name : null}
            selectedFundId={selectedFund.scheme_id}
            onSelectFund={onSelectFund}
          />
          {mode === "exposure" ? (
            <XrayExposureTable exposure={xray.exposure} pair={xray.pair} />
          ) : (
            <XrayFundPanel
              fund={selectedFund}
              thresholds={xray.thresholds}
              sectorFocus={sectorFocus}
              onSectorFocusChange={onSectorFocusChange}
              otherFunds={xray.funds.filter(f => f.scheme_id !== selectedFund.scheme_id)}
              onSelectFund={onSelectFund}
            />
          )}
        </>
      )}

      <div data-testid="mf-xr-disclaimer" className={styles.disc}>
        {copy.standardLine}
      </div>
    </div>
  );
}
