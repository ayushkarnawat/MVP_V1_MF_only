import type { Load } from "../types";
import styles from "./Xray.module.css";
import * as copy from "./xrayCopy";
import type { FundXray } from "./xrayTypes";

export interface XrayStatesProps {
  data: Load<FundXray>;
}

export function XrayStates({ data }: XrayStatesProps) {
  if (data.status === "loading") {
    return (
      <div data-testid="mf-xr-skeleton" aria-label={copy.loadingLabel} role="status">
        <div className={styles.cd} style={{ marginBottom: 16, padding: "16px 20px" }}>
          <div className={styles.sk} style={{ height: 12, width: "38%" }} />
          <div style={{ height: 10 }} />
          <div className={styles.sk} style={{ height: 22, width: "70%" }} />
          <div className={styles.f} style={{ gap: 8, marginTop: 14 }}>
            <div className={styles.sk} style={{ height: 26, width: 150 }} />
            <div className={styles.sk} style={{ height: 26, width: 170 }} />
            <div className={styles.sk} style={{ height: 26, width: 130 }} />
          </div>
        </div>
        <div className={styles.grid3}>
          {[0, 1, 2].map(idx => (
            <div key={idx} className={styles.cd} style={{ padding: "14px 16px" }}>
              <div className={styles.sk} style={{ height: 10, width: "50%" }} />
              <div style={{ height: 8 }} />
              <div className={styles.sk} style={{ height: 16, width: "80%" }} />
              <div style={{ height: 8 }} />
              <div className={styles.sk} style={{ height: 12, width: "60%" }} />
            </div>
          ))}
        </div>
        <div className={styles.panelGrid}>
          <div className={styles.cd}>
            <div className={styles.sk} style={{ height: 240, width: "100%" }} />
          </div>
          <div className={styles.cd}>
            <div className={styles.sk} style={{ height: 240, width: "100%" }} />
          </div>
        </div>
      </div>
    );
  }

  if (data.status === "error") {
    return (
      <div data-testid="mf-xr-error" role="alert" className={styles.cd} style={{ textAlign: "center", padding: "32px 24px" }}>
        <div className={styles.h3}>{copy.errorTitle}</div>
        <div style={{ marginTop: 14 }}>
          <button
            type="button"
            data-clickable
            data-effect="retry"
            className={styles.btnO}
            onClick={data.retry}
          >
            {copy.retry}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="mf-xr-empty" className={styles.cd} style={{ textAlign: "center", padding: "32px 24px" }}>
      <div className={`${styles.sm} ${styles.mu}`}>{copy.emptyText}</div>
    </div>
  );
}
