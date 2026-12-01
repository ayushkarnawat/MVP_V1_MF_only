import { useEffect } from "react";
import { X } from "lucide-react";
import { formatPercent, formatRupees } from "../../../lib/format";
import type { FundWeight } from "../types";
import { synopsisCopy, synopsisText } from "./synopsisCopy";
import { trimPercent } from "./synopsisLogic";
import styles from "./synopsisBand.module.css";

export interface SmallFundsPanelProps {
  items: FundWeight[];
  total: string;
  fundCount: number;
  linePct?: string;
  onClose: () => void;
  onShow: () => void;
}

export function SmallFundsPanel({
  items,
  total: _total,
  fundCount,
  linePct = "2",
  onClose,
  onShow,
}: SmallFundsPanelProps) {
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const line = trimPercent(linePct).slice(0, -1);

  return (
    <div
      role="dialog"
      aria-label={synopsisText(synopsisCopy.panelTitle, { line })}
      data-testid="mf-01-panel"
      className={styles.panel}
    >
      <div className={styles.panelHead}>
        <h4 className={styles.panelTitle}>{synopsisText(synopsisCopy.panelTitle, { line })}</h4>
        <button
          type="button"
          data-clickable=""
          data-effect="synopsis.panel.close"
          data-testid="mf-01-panel-close"
          aria-label={synopsisCopy.panelClose}
          className={styles.panelClose}
          onClick={onClose}
        >
          <X size={15} aria-hidden="true" />
        </button>
      </div>

      <table className={styles.panelTable}>
        <thead>
          <tr>
            <th scope="col">{synopsisCopy.panelFund}</th>
            <th scope="col">{synopsisCopy.panelMember}</th>
            <th scope="col" className={styles.panelRight}>{synopsisCopy.panelValue}</th>
            <th scope="col" className={styles.panelRight}>{synopsisCopy.panelShare}</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, index) => (
            <tr key={`${item.scheme_id}-${index}`} data-testid="mf-01-panel-row">
              <td>{item.fund_name}</td>
              <td>{item.member_names.join(", ")}</td>
              <td className={styles.panelRight}>{formatRupees(item.value)}</td>
              <td className={styles.panelRight}>
                <b>{formatPercent(item.pct)}</b>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className={styles.panelFooter}>
        <span className={styles.muted}>
          {synopsisText(synopsisCopy.panelCount, { k: items.length, n: fundCount })}
        </span>
        <button
          type="button"
          data-clickable=""
          data-effect="synopsis.panel.show"
          data-testid="mf-01-panel-show"
          className={styles.linkBtn}
          onClick={() => {
            onShow();
            onClose();
          }}
        >
          {synopsisCopy.panelShow}
        </button>
      </div>

      <div className={styles.panelNote}>
        {synopsisText(synopsisCopy.panelFootnote, { line })}
      </div>
    </div>
  );
}
