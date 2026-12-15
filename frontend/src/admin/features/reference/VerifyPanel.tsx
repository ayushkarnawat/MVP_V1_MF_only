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
    <span className={`ufa-chip ${isVerified ? "ufa-ref-chip-pos" : "ufa-ref-chip-warn"}`}>
      {status}
    </span>
  );
}

export function VerifyPanel({ entry, data, canWrite, onAction }: VerifyPanelProps) {
  return (
    <div className="ufa-card ufa-ref-panel">
      <div className="ufa-ref-panel-head">
        <span className="ufa-ref-h3">{entry.name}</span>
        <StatusChip status={entry.status} />
      </div>
      <div className="ufa-ref-note">{copy.panelNote}</div>
      <div className="ufa-ref-compare">
        <div className="ufa-ref-box-old">
          <div className="ufa-eyebrow">{copy.oldLabel}</div>
          <div className="ufa-ref-val">
            <div>{entry.current_email ?? data.current_email}</div>
            <div>{entry.phone ?? data.phone}</div>
          </div>
        </div>
        <div className="ufa-ref-box-new">
          <div className="ufa-eyebrow">{copy.fetchedLabel}</div>
          <div className="ufa-ref-val">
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
          className="ufa-ref-lnk"
        >
          {copy.openSource}
        </a>{" "}
        <span className="ufa-ref-xs-mu">{copy.sourceNote}</span>
      </div>
      {canWrite ? (
        <div className="ufa-ref-btn-row">
          <button
            type="button"
            className="ufa-btn ufa-btn-s ufa-ref-verify-btn"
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
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-testid="mf-ad-reference-keep-old"
            data-clickable=""
            data-effect="keep-old-reference"
            onClick={(e) => onAction("keep-old", e.currentTarget)}
          >
            {copy.keepOld}
          </button>
        </div>
      ) : null}
      <div className="ufa-ref-xs-mu">{copy.publishNote}</div>
    </div>
  );
}
