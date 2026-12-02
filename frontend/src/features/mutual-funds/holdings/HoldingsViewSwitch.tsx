import styles from "./Holdings.module.css";
import * as copy from "./holdingsViewCopy";
import type { HoldingsView } from "./holdingsViewLogic";

export interface HoldingsViewSwitchProps {
  view: HoldingsView;
  onViewChange: (view: HoldingsView) => void;
}

export function HoldingsViewSwitch({ view, onViewChange }: HoldingsViewSwitchProps) {
  return (
    <div data-testid="mf-hold-switch" role="group" aria-label={copy.switchByFund} className={styles.seg}>
      <button
        type="button"
        data-testid="mf-hold-switch-by-fund"
        data-clickable=""
        data-effect="switch"
        aria-pressed={view === "by-fund"}
        className={`${styles.segBtn} ${view === "by-fund" ? styles.segBtnOn : ""}`}
        onClick={() => onViewChange("by-fund")}
      >
        {copy.switchByFund}
      </button>
      <button
        type="button"
        data-testid="mf-hold-switch-across"
        data-clickable=""
        data-effect="switch"
        aria-pressed={view === "across"}
        className={`${styles.segBtn} ${view === "across" ? styles.segBtnOn : ""}`}
        onClick={() => onViewChange("across")}
      >
        {copy.switchAcross}
      </button>
      <button
        type="button"
        data-testid="mf-hold-switch-xray"
        data-clickable=""
        data-effect="switch"
        aria-pressed={view === "x-ray"}
        className={`${styles.segBtn} ${view === "x-ray" ? styles.segBtnOn : ""}`}
        onClick={() => onViewChange("x-ray")}
      >
        {copy.switchXray}
        <span className={styles.newTag} style={{ fontSize: "9px" }}>
          {copy.newTag}
        </span>
      </button>
    </div>
  );
}
