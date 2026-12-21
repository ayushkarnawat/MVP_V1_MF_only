import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { acknowledgeSource, checkSourcesNow, fetchSources, rowsForView, type SourceRow } from "./sourcesApi";
import { sourcesCopy as copy } from "./sourcesCopy";
import "./sourcesPage.css";

export interface SourcesPageProps {
  initialData?: { rows: SourceRow[] };
  me?: AdminMe;
}

const VIEWS = ["changed", "all", "user-facing", "known"] as const;
type SourceView = (typeof VIEWS)[number];
type DialogState =
  | { kind: "ack"; row: SourceRow }
  | { kind: "check" }
  | null;

function seenChipClass(row: SourceRow): string {
  const state = row.state ?? (row.seen_today === "Same" ? "ok" : row.seen_today === "404" ? "changed" : "known");
  if (state === "ok") return "ufa-chip ufa-chip-pos";
  if (state === "changed") return "ufa-chip ufa-chip-neg";
  if (state === "pending") return "ufa-chip";
  return "ufa-chip ufa-chip-warn";
}

export function SourcesPage({ initialData, me }: SourcesPageProps) {
  const [allRows, setAllRows] = useState<SourceRow[]>(initialData?.rows ?? []);
  const [loadError, setLoadError] = useState(false);
  const [view, setView] = useState<SourceView>("changed");
  const [dialog, setDialog] = useState<DialogState>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const titleId = useId();
  const reasonId = useId();

  // The backend guards "Mark as known" with dataquality.run; there is no sources.manage permission.
  const canManage = Boolean(me?.permissions.includes("dataquality.run"));
  const canRunJobs = Boolean(me?.permissions.includes("jobs.run"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchSources()
      .then((res) => {
        if (active) setAllRows(res);
      })
      .catch(() => {
        if (active) setLoadError(true);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function handleViewChange(next: SourceView) {
    setView(next);
  }

  // Fixtures drawn from the mockup carry no state; they show as they are on every tab.
  const hasState = allRows.some((row) => row.state !== undefined);
  const rows = hasState ? rowsForView(allRows, view) : allRows;
  const counts = VIEWS.map((v) => (hasState ? rowsForView(allRows, v).length : allRows.length));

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
        if (!initialData) setAllRows(await fetchSources());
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
      {row.note ? <div className="ufa-src-note">{row.note}</div> : null}
    </div>,
    row.expected,
    <span className={seenChipClass(row)}>{row.seen_today}</span>,
    row.used_by,
    row.first_seen,
    row.emailed,
    canManage ? (
      row.action === "update" ? (
        <button
          type="button"
          className="ufa-btn ufa-btn-s ufa-btn-off"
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
          className="ufa-btn ufa-btn-o ufa-btn-s"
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
      <div className="ufa-src-ph">
        <div>
          <h1 className="ufa-src-h1">{copy.title}</h1>
          <div className="ufa-src-sub">{hasState ? copy.subtitleCount(allRows.length) : copy.subtitle}</div>
        </div>
        <div className="ufa-src-actions">
          {canRunJobs ? (
            <button
              type="button"
              className="ufa-btn ufa-btn-o ufa-btn-s"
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
              className="ufa-btn ufa-btn-s ufa-btn-off"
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
        <div className="ufa-src-ban">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      <Segmented
        value={view}
        onChange={handleViewChange}
        items={copy.segments(counts).map((label, index) => ({
          value: VIEWS[index],
          label,
        }))}
      />

      {loadError ? (
        <div className="ufa-src-ban">
          <Banner tone="neg" role="alert">
            {copy.NEW_loadError}
          </Banner>
        </div>
      ) : null}

      <DataTable
        compact
        heads={[...copy.headers]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-sources-row")}
      />

      <div className="ufa-src-grid">
        <div className="ufa-card">
          <h3 className="ufa-src-h3">{copy.userFacingTitle}</h3>
          <div className="ufa-src-body">{copy.userFacingBody}</div>
        </div>
        <div className="ufa-card">
          <h3 className="ufa-src-h3">{copy.emailsTitle}</h3>
          <div className="ufa-src-body">{copy.emailsBody}</div>
        </div>
      </div>

      {dialog ? (
        <>
          <div className="ufa-src-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ufa-src-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ufa-h2">
              {dialog.kind === "ack" ? copy.NEW_ackTitle : copy.NEW_checkTitle}
            </h2>

            <div>
              <div className="ufa-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
              </div>
              <textarea
                id={reasonId}
                required
                aria-invalid={reasonError ? true : undefined}
                className={`ufa-inp ufa-reason-ta${reasonError ? " is-err" : ""}`}
                value={reason}
                onChange={(event) => setReason(event.target.value)}
              />
              {reasonError ? (
                <div role="alert" className="ufa-hint ufa-hint-err">
                  {reasonError}
                </div>
              ) : null}
            </div>

            <div className="ufa-src-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="cancel-source-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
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
