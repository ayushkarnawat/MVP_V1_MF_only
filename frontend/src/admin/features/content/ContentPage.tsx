import { useEffect, useId, useState, type KeyboardEvent } from "react";
import type { ContentKind } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { TemplatePreview } from "./TemplatePreview";
import { VersionPanel, bodyToText } from "./VersionPanel";
import {
  approveContent,
  fetchContent,
  publishContent,
  testSend,
  type ContentData,
  type ContentRow,
} from "./contentApi";
import { contentCopy as copy } from "./contentCopy";
import "./contentPage.css";

export interface ContentPageProps {
  initialData?: ContentData;
  me?: AdminMe;
}

type DialogAction = "publish" | "approve" | "test-send" | null;

const SEGMENT_KINDS: ContentKind[] = ["consent", "tutorial", "email_template"];

export function ContentPage({ initialData, me }: ContentPageProps) {
  const [kind, setKind] = useState<ContentKind>("consent");
  const [rows, setRows] = useState<ContentRow[]>(initialData?.rows ?? []);
  const [selected, setSelected] = useState<ContentRow | null>(initialData?.selected ?? null);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [dialogAction, setDialogAction] = useState<DialogAction>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const dialogTitleId = useId();
  const reasonId = useId();
  const canWrite = me ? me.role !== "support" : false;

  useEffect(() => {
    if (initialData && kind === "consent") return;
    let active = true;
    fetchContent(kind)
      .then((nextRows) => {
        if (!active) return;
        setRows(nextRows);
        setSelected(nextRows[0] ?? null);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
    };
  }, [initialData, kind]);

  function openReasonDialog(action: Exclude<DialogAction, null>) {
    setDialogAction(action);
    setReason("");
    setReasonError(null);
  }

  function closeReasonDialog() {
    setDialogAction(null);
    setReasonError(null);
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeReasonDialog();
    }
  }

  async function handleConfirm() {
    if (!selected || !dialogAction) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_reason);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    try {
      if (dialogAction === "publish") {
        const updated = await publishContent(selected.id, trimmed);
        setSelected({ ...selected, ...updated });
        setRows((prev) =>
          prev.map((row) => (row.id === selected.id ? { ...row, ...updated } : row)),
        );
      } else if (dialogAction === "approve") {
        await approveContent(selected.id, trimmed);
        const updated: ContentRow = {
          ...selected,
          status: "approved",
          approved_by: me?.id ?? "approved",
        };
        setSelected(updated);
        setRows((prev) => prev.map((row) => (row.id === selected.id ? updated : row)));
      } else {
        await testSend(selected.id, trimmed);
      }
      closeReasonDialog();
    } catch (err) {
      setReasonError(err instanceof Error ? err.message : copy.NEW_reason);
    } finally {
      setSubmitting(false);
    }
  }

  const segmentItems = SEGMENT_KINDS.map((segKind, index) => ({
    value: segKind,
    label: copy.segments[index],
  }));

  const tableRows = rows.map((row) => {
    const isSelected = selected?.id === row.id;
    const effectiveCell =
      row.effective_label === "Needs legal OK" ? (
        <span className="ad-chip ad-c-chip-warn">{row.effective_label}</span>
      ) : (
        row.effective_label
      );
    return [
      <button
        key="label"
        type="button"
        className={`ad-c-row-btn${isSelected ? " is-selected" : ""}`}
        data-clickable=""
        data-effect="select-content-version"
        onClick={() => setSelected(row)}
      >
        {row.label}
      </button>,
      <span key="ver" className={isSelected ? "is-selected" : undefined}>
        {row.version_label}
      </span>,
      effectiveCell,
      row.accepted_label,
    ];
  });

  const dialogHeading =
    dialogAction === "publish"
      ? copy.publish
      : dialogAction === "approve"
        ? copy.NEW_approve
        : copy.NEW_testSend;

  return (
    <div>
      <div className="ad-c-ph">
        <div>
          <h1 className="ad-c-h1">{copy.title}</h1>
          <div className="ad-c-sub">{copy.subtitle}</div>
        </div>
        {canWrite ? (
          <button
            type="button"
            className="ad-btn ad-btn-s"
            data-clickable=""
            data-effect="open-new-consent"
            onClick={() => openReasonDialog("approve")}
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
            {copy.newConsent}
          </button>
        ) : null}
      </div>

      {loadError ? (
        <div className="ad-c-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      <Segmented
        value={kind}
        onChange={setKind}
        items={segmentItems}
        testId="mf-ad-content-seg"
      />

      <div className="ad-c-grid">
        <DataTable
          compact
          heads={[...copy.headers]}
          rows={tableRows}
          rowTestIds={rows.map(() => "mf-ad-content-row")}
        />

        {selected ? (
          <VersionPanel
            selected={selected}
            canWrite={canWrite}
            onPublishClick={() => openReasonDialog("publish")}
            onApproveClick={() => openReasonDialog("approve")}
            onPreviewClick={() => setPreviewOpen(true)}
            onTestSendClick={() => openReasonDialog("test-send")}
          />
        ) : null}
      </div>

      {previewOpen && selected ? (
        <TemplatePreview
          item={selected}
          bodyText={bodyToText(selected)}
          onClose={() => setPreviewOpen(false)}
        />
      ) : null}

      {dialogAction && selected ? (
        <>
          <div className="ad-c-ov" aria-hidden="true" onClick={closeReasonDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={dialogTitleId}
            className="ad-c-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={dialogTitleId} className="ad-h2">
              {dialogHeading}
            </h2>
            <div>
              <div className="ad-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
                <span className="ad-chip ad-chip-neg ad-req-chip">Required</span>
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
            <div className="ad-c-dlg-actions">
              <button
                type="button"
                className="ad-btn ad-btn-o ad-btn-s"
                data-clickable=""
                data-effect="cancel-content-action"
                onClick={closeReasonDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ad-btn ad-btn-s"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-content-action"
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
