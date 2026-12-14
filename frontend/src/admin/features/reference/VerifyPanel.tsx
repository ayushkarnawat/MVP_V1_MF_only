import type { ReferenceData, ReferenceEntry } from "./referenceApi";
import { referenceCopy as copy } from "./referenceCopy";
import "./referencePage.css";

export interface VerifyPanelProps {
  entry: ReferenceEntry;
  data: ReferenceData;
  canWrite: boolean;
  onAction: (action: "verify" | "keep-old", button: HTMLButtonElement) => void;
}

export function StatusChip({ status }: { status: string }) {
  const isVerified = status.toLowerCase().startsWith("verified");
  return (
    <span className={`ad-chip ${isVerified ? "ad-ref-chip-pos" : "ad-ref-chip-warn"}`}>
      {status}
    </span>
  );
}

export function VerifyPanel({ entry, data, canWrite, onAction }: VerifyPanelProps) {
  return (
    <div className="ad-card ad-ref-panel">
      <div className="ad-ref-panel-head">
        <span className="ad-ref-h3">{entry.name}</span>
        <StatusChip status={entry.status} />
      </div>
      <div className="ad-ref-note">{copy.panelNote}</div>
      <div className="ad-ref-compare">
        <div className="ad-ref-box-old">
          <div className="ad-eyebrow">{copy.oldLabel}</div>
          <div className="ad-ref-val">
            <div>{entry.current_email ?? data.current_email}</div>
            <div>{entry.phone ?? data.phone}</div>
          </div>
        </div>
        <div className="ad-ref-box-new">
          <div className="ad-eyebrow">{copy.fetchedLabel}</div>
          <div className="ad-ref-val">
            <div>{entry.fetched_email ?? data.fetched_email}</div>
            <div>{entry.phone ?? data.phone}</div>
          </div>
        </div>
      </div>
      <div>
        <a
          href={entry.source_url}
          target="_blank"
          rel="noreferrer"
          className="ad-ref-lnk"
        >
          {copy.openSource}
        </a>{" "}
        <span className="ad-ref-xs-mu">{copy.sourceNote}</span>
      </div>
      {canWrite ? (
        <div className="ad-ref-btn-row">
          <button
            type="button"
            className="ad-btn ad-btn-s ad-ref-verify-btn"
            data-testid="mf-ad-reference-verify"
            data-clickable=""
            data-effect="verify-reference"
            onClick={(e) => onAction("verify", e.currentTarget)}
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="m5 12 5 5 9-10" />
            </svg>
            {copy.verify}
          </button>
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
            data-testid="mf-ad-reference-keep-old"
            data-clickable=""
            data-effect="keep-old-reference"
            onClick={(e) => onAction("keep-old", e.currentTarget)}
          >
            {copy.keepOld}
          </button>
        </div>
      ) : null}
      <div className="ad-ref-xs-mu">{copy.publishNote}</div>
    </div>
  );
}
