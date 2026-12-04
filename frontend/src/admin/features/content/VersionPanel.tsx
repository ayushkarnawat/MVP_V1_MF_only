import type { ContentRow } from "./contentApi";
import { contentCopy as copy } from "./contentCopy";
import "./contentPage.css";

export interface VersionPanelProps {
  selected: ContentRow;
  canWrite: boolean;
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
  if (status === "published") return "ad-chip ad-c-chip-pos";
  if (status === "draft") return "ad-chip ad-c-chip-warn";
  return "ad-chip ad-c-chip-muted";
}

export function VersionPanel({
  selected,
  canWrite,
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
    <div className="ad-card">
      <div className="ad-c-head">
        <span className="ad-c-h3">{headingText}</span>
        <span className={statusChipClass(selected.status)}>{statusText}</span>
      </div>

      <div className="ad-c-note">{bodyToText(selected)}</div>

      <div className="ad-c-meta-grid">
        <div>
          <div className="ad-lbl">{copy.effectiveFrom}</div>
          <div className="ad-c-meta-box">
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
          <div className="ad-lbl">{copy.whoMustAccept}</div>
          <div className="ad-c-meta-box">{copy.firstUse}</div>
        </div>
      </div>

      <div className="ad-c-pub-note">{copy.publishNote}</div>

      <div className="ad-c-actions">
        {canWrite ? (
          <button
            type="button"
            className={`ad-btn${publishOff ? " ad-btn-off" : ""}`}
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
          className="ad-btn ad-btn-o ad-btn-s"
          data-testid="mf-ad-content-preview"
          data-clickable=""
          data-effect="preview-content"
          onClick={onPreviewClick}
        >
          {copy.preview}
        </button>

        {canWrite && needsLegal ? (
          <button
            type="button"
            className="ad-btn ad-btn-o ad-btn-s"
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
            className="ad-btn ad-btn-o ad-btn-s"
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
