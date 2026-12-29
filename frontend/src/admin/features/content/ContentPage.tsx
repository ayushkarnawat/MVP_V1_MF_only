import { useEffect, useId, useState, type KeyboardEvent } from "react";
import type { ContentKind } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { AdminRequestError } from "../../lib/adminApi";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Segmented } from "../../ui/Segmented";
import { TemplatePreview } from "./TemplatePreview";
import { VersionPanel, bodyToText } from "./VersionPanel";
import {
  approveContent,
  fetchContent,
  pickInitialRow,
  publishContent,
  seedConsents,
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

const SEGMENT_KINDS: ContentKind[] = ["consent", "tutorial", "email_template", "mira_explainer"];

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
  // Record approval and Publish need settings.approve (Owner) on the backend; Ops saw the buttons and got a refusal.
  const canApprove = Boolean(me?.permissions.includes("settings.approve"));
  const canSeed = Boolean(me?.permissions.includes("settings.draft"));
  const [loaded, setLoaded] = useState(Boolean(initialData));
  const [seedState, setSeedState] = useState<"idle" | "working" | "failed">("idle");

  useEffect(() => {
    if (initialData && kind === "consent") return;
    let active = true;
    fetchContent(kind)
      .then((nextRows) => {
        if (!active) return;
        setRows(nextRows);
        setSelected(pickInitialRow(nextRows));
        setLoaded(true);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : copy.title);
      });
    return () => {
      active = false;
    };
  }, [initialData, kind]);

  // fix/admin-rc7: the Vault drafts are created at server start-up only when an Owner already exists.
  // If they are missing, an Owner or Ops can create them here (drafts only; approval stays separate).
  const vaultMissing = kind === "consent" && loaded && !rows.some((row) => row.key === "vault_storing");
  async function handleSeed() {
    setSeedState("working");
    try {
      await seedConsents();
      const nextRows = await fetchContent("consent");
      setRows(nextRows);
      setSelected(pickInitialRow(nextRows));
      setSeedState("idle");
    } catch {
      setSeedState("failed");
    }
  }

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
      if (dialogAction === "publish" || dialogAction === "approve") {
        // The backend returns the updated row; merging it moves the page to the new
        // status at once (Publish then turns off), instead of keeping the old status.
        const returned =
          dialogAction === "publish"
            ? await publishContent(selected.id, trimmed)
            : await approveContent(selected.id, trimmed);
        const updated: ContentRow = { ...selected, ...returned };
        setSelected(updated);
        setRows((prev) => prev.map((row) => (row.id === selected.id ? updated : row)));
      } else {
        await testSend(selected.id, trimmed);
      }
      closeReasonDialog();
    } catch (err) {
      if (err instanceof AdminRequestError && err.status === 422 && err.detail === "Content is not publishable") {
        setReasonError(copy.NEW_notPublishable);
      } else {
        setReasonError(err instanceof Error ? err.message : copy.NEW_reason);
      }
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
        <span className="ufa-chip ufa-c-chip-warn">{row.effective_label}</span>
      ) : (
        row.effective_label
      );
    return [
      <button
        key="label"
        type="button"
        className={`ufa-c-row-btn${isSelected ? " is-selected" : ""}`}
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
      <div className="ufa-c-ph">
        <div>
          <h1 className="ufa-c-h1">{copy.title}</h1>
          <div className="ufa-c-sub">{copy.subtitle}</div>
        </div>
        {/* "New consent version" is hidden until a real create-draft dialog exists:
            it used to open the approval dialog and record an approval on the
            selected row. */}
      </div>

      {loadError ? (
        <div className="ufa-c-status">
          <Banner tone="neg" role="alert">
            {loadError}
          </Banner>
        </div>
      ) : null}

      <div className="ufa-c-help" data-testid="mf-ad-content-help">
        <div className="ufa-c-help-title">{copy.NEW_helpTitle}</div>
        <ol className="ufa-c-help-steps">
          {copy.NEW_helpSteps.map((step) => <li key={step}>{step}</li>)}
        </ol>
        {!canApprove ? <div className="ufa-c-help-note">{copy.NEW_helpOwnerOnly}</div> : null}
      </div>

      {vaultMissing ? (
        <div className="ufa-c-status">
          <Banner tone="warn" role="status">
            {copy.NEW_vaultMissing}{" "}
            {canSeed ? (
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                data-testid="mf-ad-content-seed"
                data-clickable=""
                data-effect="seed-consent-drafts"
                disabled={seedState === "working"}
                onClick={handleSeed}
              >
                {copy.NEW_seed}
              </button>
            ) : null}
            {seedState === "failed" ? <span role="alert"> {copy.NEW_seedFailed}</span> : null}
          </Banner>
        </div>
      ) : null}

      <Segmented
        value={kind}
        onChange={setKind}
        items={segmentItems}
        testId="mf-ad-content-seg"
      />

      <div className="ufa-c-grid">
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
            canApprove={canApprove}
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
          <div className="ufa-c-ov" aria-hidden="true" onClick={closeReasonDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={dialogTitleId}
            className="ufa-c-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={dialogTitleId} className="ufa-h2">
              {dialogHeading}
            </h2>
            <div>
              <div className="ufa-lbl">
                <label htmlFor={reasonId}>{copy.NEW_reason}</label>
                <span className="ufa-chip ufa-chip-neg ufa-req-chip">Required</span>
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
            <div className="ufa-c-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="cancel-content-action"
                onClick={closeReasonDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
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
