import type { ContentRow } from "./contentApi";
import { contentCopy as copy } from "./contentCopy";
import "./contentPage.css";

export interface VersionPanelProps {
  selected: ContentRow;
  canWrite: boolean;
  /** Record approval and Publish need settings.approve (an Owner). Defaults to canWrite. */
  canApprove?: boolean;
  onPublishClick: () => void;
  onApproveClick: () => void;
  onPreviewClick: () => void;
  onTestSendClick: () => void;
}

function bodyToText(item: ContentRow): string {
  if (typeof item.body === "object" && item.body !== null && !Array.isArray(item.body)) {
    const text = (item.body as { text?: unknown }).text;
    if (typeof text === "string" && text.trim()) return text;
  }
  if (item.key === "vault_storing") return copy.vaultText;
  return typeof item.body === "string" ? item.body : JSON.stringify(item.body);
}

function statusChipClass(status: ContentRow["status"]): string {
  if (status === "published") return "ufa-chip ufa-c-chip-pos";
  if (status === "draft") return "ufa-chip ufa-c-chip-warn";
  return "ufa-chip ufa-c-chip-muted";
}

export function VersionPanel({
  selected,
  canWrite,
  canApprove = canWrite,
  onPublishClick,
  onApproveClick,
  onPreviewClick,
  onTestSendClick,
}: VersionPanelProps) {
  const needsLegal = selected.needs_legal_ok && !selected.approved_by;
  // Only drafts and approved versions can be published; once published (or retired)
  // the action is off so a second click cannot produce a refusal.
  const notPublishable = selected.status === "published" || selected.status === "retired";
  const publishOff = needsLegal || notPublishable;
  // Fall back to the key / version number so the heading never reads "undefined".
  const headingText = `${selected.label || selected.key} · ${selected.version_label || `v${selected.version}`}`;
  const statusText = selected.status === "draft" ? copy.draft : selected.status;

  return (
    <div className="ufa-card">
      <div className="ufa-c-head">
        <span className="ufa-c-h3">{headingText}</span>
        <span className={statusChipClass(selected.status)}>{statusText}</span>
      </div>

      <div className="ufa-c-note">{bodyToText(selected)}</div>

      <div className="ufa-c-meta-grid">
        <div>
          <div className="ufa-lbl">{copy.effectiveFrom}</div>
          <div className="ufa-c-meta-box">
            <svg
              viewBox="0 0 24 24"
              width="15"
              height="15"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <rect x="3" y="5" width="18" height="16" rx="2" />
              <path d="M3 10h18M8 3v4M16 3v4" />
            </svg>
            <span>{selected.effective_from ?? copy.onRelease}</span>
          </div>
        </div>
        <div>
          <div className="ufa-lbl">{copy.whoMustAccept}</div>
          <div className="ufa-c-meta-box">{copy.firstUse}</div>
        </div>
      </div>

      <div className="ufa-c-pub-note">{copy.publishNote}</div>

      <div className="ufa-c-actions">
        {canWrite && canApprove ? (
          <button
            type="button"
            className={`ufa-btn${publishOff ? " ufa-btn-off" : ""}`}
            aria-disabled={publishOff ? "true" : undefined}
            data-testid="mf-ad-content-publish"
            data-clickable=""
            data-effect="publish-content"
            onClick={() => {
              if (publishOff) return;
              onPublishClick();
            }}
          >
            {selected.status === "published" ? copy.NEW_published : copy.publish}
          </button>
        ) : null}

        <button
          type="button"
          className="ufa-btn ufa-btn-o ufa-btn-s"
          data-testid="mf-ad-content-preview"
          data-clickable=""
          data-effect="preview-content"
          onClick={onPreviewClick}
        >
          {copy.preview}
        </button>

        {canWrite && canApprove && needsLegal ? (
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-clickable=""
            data-effect="approve-content"
            onClick={onApproveClick}
          >
            {copy.NEW_approve}
          </button>
        ) : null}

        {canWrite && selected.kind === "email_template" ? (
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-testid="mf-ad-content-test-send"
            data-clickable=""
            data-effect="test-send-content"
            onClick={onTestSendClick}
          >
            {copy.NEW_testSend}
          </button>
        ) : null}
      </div>
    </div>
  );
}

export { bodyToText };
