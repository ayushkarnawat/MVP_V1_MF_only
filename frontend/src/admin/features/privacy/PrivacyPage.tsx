import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { AdminPermissionError } from "../../lib/adminApi";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { ReasonField } from "../../ui/ReasonField";
import { EraseDialog } from "./EraseDialog";
import { LogRequestDialog } from "./LogRequestDialog";
import { approveExport, closeRequest, exportRequest, fetchPrivacy, type PrivacyRow } from "./privacyApi";
import { privacyCopy as copy } from "./privacyCopy";
import "./privacyPage.css";

export interface PrivacyPageProps {
  initialData?: PrivacyRow[];
  me?: AdminMe;
}

function statusChipClass(row: PrivacyRow): string {
  if (row.status === "export_ready" || row.download_status) return "ad-chip ad-p-chip-w";
  if (row.status === "in_grace") return "ad-chip ad-p-chip-m";
  if (row.status === "open") return "ad-chip ad-p-chip-n";
  if (row.status === "done") return "ad-chip ad-p-chip-pos";
  return "ad-chip ad-p-chip-m";
}

export function PrivacyPage({ initialData, me }: PrivacyPageProps) {
  const [rows, setRows] = useState<PrivacyRow[]>(initialData ?? []);
  const [logOpen, setLogOpen] = useState(false);
  const [eraseTarget, setEraseTarget] = useState<PrivacyRow | null>(null);
  const [exportTarget, setExportTarget] = useState<PrivacyRow | null>(null);
  const [approveTarget, setApproveTarget] = useState<PrivacyRow | null>(null);
  const [recordTarget, setRecordTarget] = useState<PrivacyRow | null>(null);
  const [exportReason, setExportReason] = useState("");
  const [exportError, setExportError] = useState<string | null>(null);
  const [approveReason, setApproveReason] = useState("");
  const [approveError, setApproveError] = useState<string | null>(null);
  const [closeReason, setCloseReason] = useState("");
  const [closeError, setCloseError] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const exportTitleId = useId();
  const approveTitleId = useId();
  const recordTitleId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  const canManage = me ? me.permissions.includes("privacy.manage") : true;
  const isOwner = me?.role === "owner";

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchPrivacy()
      .then((data) => {
        if (active) setRows(data);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function openExportDialog(row: PrivacyRow, button: HTMLButtonElement) {
    triggerRef.current = button;
    setExportTarget(row);
    setExportReason("");
    setExportError(null);
  }

  function closeExportDialog() {
    setExportTarget(null);
    setExportError(null);
    triggerRef.current?.focus();
  }

  function openApproveDialog(row: PrivacyRow, button: HTMLButtonElement) {
    triggerRef.current = button;
    setApproveTarget(row);
    setApproveReason("");
    setApproveError(null);
  }

  function closeApproveDialog() {
    setApproveTarget(null);
    setApproveError(null);
    triggerRef.current?.focus();
  }

  function handleApproveKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeApproveDialog();
    }
  }

  function openRecordDialog(row: PrivacyRow, button: HTMLButtonElement) {
    triggerRef.current = button;
    setRecordTarget(row);
    setCloseReason("");
    setCloseError(null);
  }

  function closeRecordDialog() {
    setRecordTarget(null);
    setCloseError(null);
    triggerRef.current?.focus();
  }

  function handleExportKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeExportDialog();
    }
  }

  function handleRecordKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeRecordDialog();
    }
  }

  async function handleExportSubmit() {
    if (!exportTarget) return;
    const trimmed = exportReason.trim();
    if (!trimmed) {
      setExportError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setExportError(null);
    try {
      const blob = await exportRequest(exportTarget.id, trimmed);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${exportTarget.id}.zip`;
      link.click();
      URL.revokeObjectURL(url);
      closeExportDialog();
    } catch (err) {
      setExportError(err instanceof Error ? err.message : copy.NEW_export);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleApproveSubmit() {
    if (!approveTarget) return;
    if (me?.id && approveTarget.logged_by && approveTarget.logged_by === me.id) {
      setApproveError(copy.NEW_selfApprovalBlocked);
      return;
    }
    const trimmed = approveReason.trim();
    if (!trimmed) {
      setApproveError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setApproveError(null);
    try {
      await approveExport(approveTarget.id, trimmed);
      setRows((prev) =>
        prev.map((item) =>
          item.id === approveTarget.id
            ? {
                ...item,
                download_approved: true,
                download_status: null,
                status: "export_ready",
                status_label: copy.downloadExport,
                action_label: copy.downloadExport,
                approved_by: me?.id ?? "approved",
              }
            : item
        )
      );
      closeApproveDialog();
    } catch (err) {
      if (err instanceof AdminPermissionError && err.detail) {
        setApproveError(err.detail);
      } else {
        setApproveError(err instanceof Error ? err.message : copy.NEW_approveDownload);
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function handleCloseRequest() {
    if (!recordTarget) return;
    const trimmed = closeReason.trim();
    if (!trimmed) {
      setCloseError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setCloseError(null);
    try {
      await closeRequest(recordTarget.id, trimmed);
      setRows((prev) =>
        prev.map((item) =>
          item.id === recordTarget.id ? { ...item, status: "done" } : item
        )
      );
      closeRecordDialog();
    } catch (err) {
      setCloseError(err instanceof Error ? err.message : copy.NEW_close);
    } finally {
      setSubmitting(false);
    }
  }

  const tableRows = rows.map((row) => {
    const isWaitingApproval = Boolean(row.download_status);
    const isExport = Boolean(row.download_approved);
    const isErase = row.kind === "erasure" && row.status !== "done" && row.status !== "rejected";

    const testId = isExport
      ? "mf-ad-privacy-export"
      : isErase
        ? "mf-ad-privacy-erase"
        : undefined;

    return [
      row.received_label,
      row.account_label,
      row.kind_label,
      row.due_label,
      <span key="status" className={statusChipClass(row)}>
        {isWaitingApproval ? row.download_status : row.status_label}
      </span>,
      canManage && isWaitingApproval ? (
        isOwner ? (
          <button
            key="action"
            type="button"
            className="ad-p-lnk"
            data-testid="mf-ad-privacy-approve"
            data-clickable=""
            data-effect="open-privacy-approve"
            onClick={(event) => openApproveDialog(row, event.currentTarget)}
          >
            {copy.NEW_approveDownload}
          </button>
        ) : null
      ) : canManage ? (
        <button
          key="action"
          type="button"
          className="ad-p-lnk"
          data-testid={testId}
          data-clickable=""
          data-effect={isExport ? "open-privacy-export" : isErase ? "open-privacy-erase" : "open-privacy-record"}
          onClick={(event) => {
            if (isExport) {
              openExportDialog(row, event.currentTarget);
            } else if (isErase) {
              triggerRef.current = event.currentTarget;
              setEraseTarget(row);
            } else {
              openRecordDialog(row, event.currentTarget);
            }
          }}
        >
          {row.action_label}
        </button>
      ) : null,
    ];
  });

  return (
    <div>
      <div className="ad-p-ph">
        <div>
          <h1 className="ad-p-h1">{copy.title}</h1>
          <div className="ad-p-sub">{copy.subtitle}</div>
        </div>
        {canManage ? (
          <button
            type="button"
            data-testid="mf-ad-privacy-log"
            data-clickable=""
            data-effect="open-log-privacy-request"
            className="ad-btn ad-btn-s"
            onClick={(event) => {
              triggerRef.current = event.currentTarget;
              setLogOpen(true);
            }}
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
            {copy.log}
          </button>
        ) : null}
      </div>

      {loadError ? (
        <Banner tone="neg" role="alert">
          {loadError}
        </Banner>
      ) : null}

      <DataTable
        heads={[...copy.headers, ""]}
        rows={tableRows}
        rowTestIds={rows.map(() => "mf-ad-privacy-row")}
      />

      <div className="ad-p-ban-mt">
        <Banner tone="info">{copy.footer}</Banner>
      </div>

      {logOpen ? (
        <LogRequestDialog
          onClose={() => {
            setLogOpen(false);
            triggerRef.current?.focus();
          }}
          onSaved={(created) => {
            setRows((prev) => [
              {
                ...created,
                received_label: created.received_at,
                kind_label: created.detail || created.kind,
                due_label: created.due_at,
                status_label: created.status,
                action_label: copy.open,
              },
              ...prev,
            ]);
            setLogOpen(false);
            triggerRef.current?.focus();
          }}
        />
      ) : null}

      {eraseTarget ? (
        <EraseDialog
          row={eraseTarget}
          onClose={() => {
            setEraseTarget(null);
            triggerRef.current?.focus();
          }}
          onErased={(id) => {
            setRows((prev) => prev.map((item) => (item.id === id ? { ...item, status: "in_grace" } : item)));
            setEraseTarget(null);
            triggerRef.current?.focus();
          }}
        />
      ) : null}

      {exportTarget ? (
        <>
          <div className="ad-p-ov" aria-hidden="true" onClick={closeExportDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={exportTitleId}
            className="ad-p-dlg"
            onKeyDown={handleExportKeyDown}
          >
            <div className="ad-p-fb">
              <h2 id={exportTitleId} className="ad-h2">
                {copy.NEW_exportTitle}
              </h2>
              <button
                type="button"
                className="ad-drawer-close"
                aria-label={copy.NEW_cancel}
                data-clickable=""
                data-effect="close-export-dialog"
                onClick={closeExportDialog}
              >
                <svg
                  viewBox="0 0 24 24"
                  width="18"
                  height="18"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 6l12 12M18 6 6 18" />
                </svg>
              </button>
            </div>

            <div className="ad-p-sm">
              {exportTarget.account_label} · {exportTarget.kind_label}
            </div>

            <ReasonField
              value={exportReason}
              onChange={setExportReason}
              label={copy.NEW_reason}
              hint=""
              error={exportError}
            />

            <div className="ad-p-dlg-actions">
              <button
                type="button"
                className="ad-btn ad-p-btn-grow"
                disabled={submitting}
                data-clickable=""
                data-effect="submit-privacy-export"
                onClick={handleExportSubmit}
              >
                {copy.NEW_export}
              </button>
              <button
                type="button"
                className="ad-btn ad-btn-o"
                data-clickable=""
                data-effect="cancel-privacy-export"
                onClick={closeExportDialog}
              >
                {copy.NEW_cancel}
              </button>
            </div>
          </div>
        </>
      ) : null}

      {approveTarget ? (() => {
        const isSelfLogged = Boolean(me?.id && approveTarget.logged_by && approveTarget.logged_by === me.id);
        return (
          <>
            <div className="ad-p-ov" aria-hidden="true" onClick={closeApproveDialog} />
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby={approveTitleId}
              className="ad-p-dlg"
              onKeyDown={handleApproveKeyDown}
            >
              <div className="ad-p-fb">
                <h2 id={approveTitleId} className="ad-h2">
                  {copy.NEW_approveDownload}
                </h2>
                <button
                  type="button"
                  className="ad-drawer-close"
                  aria-label={copy.NEW_cancel}
                  data-clickable=""
                  data-effect="close-approve-dialog"
                  onClick={closeApproveDialog}
                >
                  <svg
                    viewBox="0 0 24 24"
                    width="18"
                    height="18"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M6 6l12 12M18 6 6 18" />
                  </svg>
                </button>
              </div>

              <div className="ad-p-sm">
                {approveTarget.account_label} · {approveTarget.kind_label}
              </div>

              {isSelfLogged ? (
                <Banner tone="warn" role="alert">
                  {copy.NEW_selfApprovalBlocked}
                </Banner>
              ) : (
                <ReasonField
                  value={approveReason}
                  onChange={setApproveReason}
                  label={copy.NEW_reason}
                  hint=""
                  error={approveError}
                />
              )}

              <div className="ad-p-dlg-actions">
                <button
                  type="button"
                  className="ad-btn ad-p-btn-grow"
                  disabled={submitting || isSelfLogged}
                  data-clickable=""
                  data-effect="submit-privacy-approve"
                  onClick={handleApproveSubmit}
                >
                  {copy.NEW_approveDownload}
                </button>
                <button
                  type="button"
                  className="ad-btn ad-btn-o"
                  data-clickable=""
                  data-effect="cancel-privacy-approve"
                  onClick={closeApproveDialog}
                >
                  {copy.NEW_cancel}
                </button>
              </div>
            </div>
          </>
        );
      })() : null}

      {recordTarget ? (
        <>
          <div className="ad-p-ov" aria-hidden="true" onClick={closeRecordDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={recordTitleId}
            className="ad-p-dlg"
            onKeyDown={handleRecordKeyDown}
          >
            <div className="ad-p-fb">
              <h2 id={recordTitleId} className="ad-h2">
                {recordTarget.account_label}
              </h2>
              <button
                type="button"
                className="ad-drawer-close"
                aria-label={copy.NEW_cancel}
                data-clickable=""
                data-effect="close-privacy-record"
                onClick={closeRecordDialog}
              >
                <svg
                  viewBox="0 0 24 24"
                  width="18"
                  height="18"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                >
                  <path d="M6 6l12 12M18 6 6 18" />
                </svg>
              </button>
            </div>

            <div className="ad-p-sm">
              {recordTarget.kind_label} · {recordTarget.status_label}
            </div>

            <pre className="ad-p-pre">{JSON.stringify(recordTarget.record, null, 2)}</pre>

            {recordTarget.status !== "done" ? (
              <>
                <ReasonField
                  value={closeReason}
                  onChange={setCloseReason}
                  label={copy.NEW_reason}
                  hint=""
                  error={closeError}
                />
                <div className="ad-p-dlg-actions">
                  <button
                    type="button"
                    className="ad-btn ad-p-btn-grow"
                    disabled={submitting}
                    data-clickable=""
                    data-effect="submit-close-privacy-request"
                    onClick={handleCloseRequest}
                  >
                    {copy.NEW_close}
                  </button>
                  <button
                    type="button"
                    className="ad-btn ad-btn-o"
                    data-clickable=""
                    data-effect="cancel-close-privacy-request"
                    onClick={closeRecordDialog}
                  >
                    {copy.NEW_cancel}
                  </button>
                </div>
              </>
            ) : (
              <div className="ad-p-dlg-actions">
                <button
                  type="button"
                  className="ad-btn ad-btn-o"
                  data-clickable=""
                  data-effect="close-privacy-record"
                  onClick={closeRecordDialog}
                >
                  {copy.NEW_cancel}
                </button>
              </div>
            )}
          </div>
        </>
      ) : null}
    </div>
  );
}
