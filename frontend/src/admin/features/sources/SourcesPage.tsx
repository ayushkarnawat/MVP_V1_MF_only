import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { acknowledgeSource, checkSourcesNow, fetchSources, type SourceRow } from "./sourcesApi";
import { sourcesCopy as copy } from "./sourcesCopy";
import "./sourcesPage.css";

export interface SourcesPageProps {
  initialData?: { rows: SourceRow[] };
  me?: AdminMe;
}

const VIEWS = ["changed", "all", "user-facing", "resolved"] as const;
type SourceView = (typeof VIEWS)[number];
type DialogState =
  | { kind: "ack"; row: SourceRow }
  | { kind: "check" }
  | null;

function seenChipClass(seen: string): string {
  if (seen === "Same") return "ad-chip ad-chip-pos";
  if (seen === "404") return "ad-chip ad-chip-neg";
  return "ad-chip ad-chip-warn";
}

export function SourcesPage({ initialData, me }: SourcesPageProps) {
  const [rows, setRows] = useState<SourceRow[]>(initialData?.rows ?? []);
  const [view, setView] = useState<SourceView>("changed");
  const [dialog, setDialog] = useState<DialogState>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const titleId = useId();
  const reasonId = useId();

  const canManage = Boolean(me?.permissions.includes("sources.manage"));
  const canRunJobs = Boolean(me?.permissions.includes("jobs.run"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchSources("changed")
      .then((res) => {
        if (active) setRows(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [initialData]);

  async function handleViewChange(next: SourceView) {
    setView(next);
    if (initialData) return;
    try {
      const res = await fetchSources(next);
      setRows(res);
    } catch {
      // Keep existing rows if fetch fails.
    }
  }

  function openDialog(next: Exclude<DialogState, null>, button: HTMLButtonElement) {
    triggerRef.current = button;
    setDialog(next);
    setReason("");
    setReasonError(null);
  }

  function closeDialog() {
    setDialog(null);
    setReasonError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  async function handleConfirm() {
    if (!dialog) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    try {
      if (dialog.kind === "ack") {
        await acknowledgeSource(dialog.row.name, trimmed);
        setStatusMessage(copy.NEW_known);
      } else {
        await checkSourcesNow(trimmed);
        setStatusMessage(copy.NEW_queued);
      }
      closeDialog();
    } finally {
      setSubmitting(false);
    }
  }

  const tableRows = rows.map((row) => [
    <div>
      <b>{row.label}</b>
      {row.note ? <div className="ad-src-note">{row.note}</div> : null}
    </div>,
    row.expected,
    <span className={seenChipClass(row.seen_today)}>{row.seen_today}</span>,
    row.used_by,
    row.first_seen,
    row.emailed,
    canManage ? (
      row.action === "update" ? (
        <button
          type="button"
          className="ad-btn ad-btn-s ad-btn-off"
          aria-disabled="true"
          data-clickable=""
          data-effect="update-source-disabled"
          onClick={() => {}}
        >
          {copy.updateAddress}
        </button>
      ) : row.action === "acknowledge" ? (
        <button
          type="button"
          className="ad-btn ad-btn-o ad-btn-s"
          data-testid="mf-ad-sources-ack"
          data-clickable=""
          data-effect="open-ack-source"
          onClick={(event) => openDialog({ kind: "ack", row }, event.currentTarget)}
        >
          {copy.acknowledge}
        </button>
      ) : null
    ) : null,
  ]);

  return (
    <div>
      <div className="ad-src-ph">
        <div>
          <h1 className="ad-src-h1">{copy.title}</h1>
          <div className="ad-src-sub">{copy.subtitle}</div>
        </div>
        <div className="ad-src-actions">
          {canRunJobs ? (
            <button
              type="button"
              className="ad-btn ad-btn-o ad-btn-s"
              data-testid="mf-ad-sources-check-now"
              data-clickable=""
              data-effect="open-check-sources"
              onClick={(event) => openDialog({ kind: "check" }, event.currentTarget)}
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
                <path d="M20 11a8 8 0 0 0-14.5-4.5L4 8M4 4v4h4M4 13a8 8 0 0 0 14.5 4.5L20 16M20 20v-4h-4" />
              </svg>
              {copy.checkNow}
            </button>
          ) : null}
          {canManage ? (
            <button
              type="button"
              className="ad-btn ad-btn-s ad-btn-off"
              aria-disabled="true"
              data-clickable=""
              data-effect="add-source-disabled"
              onClick={() => {}}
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
                <path d="M12 5v14M5 12h14" />
              </svg>
              {copy.addSource}
            </button>
          ) : null}
        </div>
      </div>

      {statusMessage ? (
        <div className="ad-src-ban">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      <Segmented
        value={view}
        onChange={handleViewChange}
        items={copy.segments.map((label, index) => ({
          value: VIEWS[index],
          label,
        }))}
      />

      <DataTable
        compact
        heads={[...copy.headers]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-sources-row")}
      />

      <div className="ad-src-grid">
        <div className="ad-card">
          <h3 className="ad-src-h3">{copy.userFacingTitle}</h3>
          <div className="ad-src-body">{copy.userFacingBody}</div>
        </div>
        <div className="ad-card">
          <h3 className="ad-src-h3">{copy.emailsTitle}</h3>
          <div className="ad-src-body">{copy.emailsBody}</div>
        </div>
      </div>

      {dialog ? (
        <>
          <div className="ad-src-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ad-src-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ad-h2">
              {dialog.kind === "ack" ? copy.NEW_ackTitle : copy.NEW_checkTitle}
            </h2>

            <div>
              <div className="ad-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
              </div>
              <textarea
                id={reasonId}
                required
                aria-invalid={reasonError ? true : undefined}
                className={`ad-inp ad-reason-ta${reasonError ? " is-err" : ""}`}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
              {reasonError ? (
                <div role="alert" className="ad-hint ad-hint-err">
                  {reasonError}
                </div>
              ) : null}
            </div>

            <div className="ad-src-dlg-actions">
              <button
                type="button"
                className="ad-btn ad-btn-o ad-btn-s"
                data-clickable=""
                data-effect="cancel-source-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ad-btn ad-btn-s"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-source-dialog"
                onClick={handleConfirm}
              >
                {copy.NEW_confirm}
              </button>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
