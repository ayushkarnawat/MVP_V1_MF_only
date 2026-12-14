import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles, type KpiTileItem } from "../../ui/KpiTiles";
import { fetchResults, rebuildResults, releaseStuck, type ResultsData } from "./resultsApi";
import { resultsCopy as copy } from "./resultsCopy";
import "./resultsPage.css";

export interface ResultsPageProps {
  initialData?: ResultsData;
  me?: AdminMe;
  nowIso?: string;
}

type DialogState =
  | { kind: "rebuild" }
  | { kind: "release"; accountId: string; accountLabel: string }
  | null;

export function ResultsPage({ initialData, me }: ResultsPageProps) {
  const [data, setData] = useState<ResultsData | null>(initialData ?? null);
  const [dialog, setDialog] = useState<DialogState>(null);
  const [scope, setScope] = useState<"all" | "family">("all");
  const [accountId, setAccountId] = useState("");
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const titleId = useId();
  const scopeId = useId();
  const accountInputId = useId();
  const reasonId = useId();

  const canRebuild = Boolean(me?.permissions.includes("results.rebuild"));

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchResults()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [initialData]);

  function openDialog(next: Exclude<DialogState, null>, button: HTMLButtonElement) {
    triggerRef.current = button;
    setDialog(next);
    setScope("all");
    setAccountId("");
    setReason("");
    setReasonError(null);
    setError(null);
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
    const trimmedReason = reason.trim();
    if (!trimmedReason) {
      setReasonError(copy.NEW_reason);
      return;
    }
    if (dialog.kind === "rebuild" && scope === "family" && !accountId.trim()) {
      setReasonError(copy.NEW_account);
      return;
    }

    setSubmitting(true);
    setReasonError(null);
    setError(null);
    try {
      if (dialog.kind === "rebuild") {
        await rebuildResults({
          scope,
          account_id: scope === "family" ? accountId.trim() : null,
          reason: trimmedReason,
        });
      } else {
        await releaseStuck(dialog.accountId, trimmedReason);
        setData((prev) =>
          prev
            ? {
                ...prev,
                stuck: prev.stuck.filter((item) => item.account_id !== dialog.accountId),
              }
            : prev
        );
      }
      closeDialog();
    } catch (err) {
      if (err instanceof Error && err.message.includes("(409)")) {
        setError(copy.NEW_claimed);
      } else {
        setError(copy.NEW_claimed);
      }
    } finally {
      setSubmitting(false);
    }
  }

  const execution = data?.execution ?? null;
  const pct =
    execution && execution.total > 0
      ? Math.min(100, Math.max(0, Math.round(((execution.done + execution.failed + execution.skipped) / execution.total) * 100)))
      : 0;

  const executionTiles: KpiTileItem[] = execution
    ? [
        { key: "done", label: copy.NEW_done, value: execution.done, tone: "pos" },
        {
          key: "failed",
          label: copy.NEW_failed,
          value: execution.failed,
          tone: execution.failed > 0 ? "neg" : "neutral",
        },
        { key: "skipped", label: copy.NEW_skipped, value: execution.skipped, tone: "neutral" },
      ]
    : [];

  const stuckRows = (data?.stuck ?? []).map((item) => [
    item.account_label,
    item.claimed_at,
    canRebuild ? (
      <button
        type="button"
        className="ad-btn ad-btn-o ad-btn-s"
        data-clickable=""
        data-effect="open-release-stuck"
        onClick={(event) =>
          openDialog(
            { kind: "release", accountId: item.account_id, accountLabel: item.account_label },
            event.currentTarget
          )
        }
      >
        {copy.NEW_release}
      </button>
    ) : null,
  ]);

  return (
    <div>
      <div className="ad-res-ph">
        <div>
          <h1 className="ad-res-h1">{copy.NEW_title}</h1>
          <div className="ad-res-sub">{copy.NEW_subtitle}</div>
        </div>
        {canRebuild ? (
          <button
            type="button"
            className="ad-btn ad-btn-s"
            data-testid="mf-ad-results-rebuild"
            data-clickable=""
            data-effect="open-rebuild-results"
            onClick={(event) => openDialog({ kind: "rebuild" }, event.currentTarget)}
          >
            {copy.NEW_rebuild}
          </button>
        ) : null}
      </div>

      {error ? (
        <div className="ad-res-ban">
          <Banner tone="neg" role="alert">
            {error}
          </Banner>
        </div>
      ) : null}

      {execution ? (
        <div className="ad-card ad-res-card">
          <div className="ad-res-head">
            <h2 className="ad-res-h2">{copy.NEW_progress}</h2>
            <span
              className={`ad-chip ${
                execution.status === "running" ? "ad-res-chip-info" : "ad-res-chip-pos"
              }`}
            >
              {execution.status === "running" ? copy.NEW_running : copy.NEW_summary}
            </span>
          </div>

          <div
            data-testid="mf-ad-results-progress"
            role="progressbar"
            aria-label={copy.NEW_progress}
            aria-valuenow={pct}
            aria-valuemin={0}
            aria-valuemax={100}
            className="ad-res-bar"
          >
            <div className="ad-res-bar-fill" style={{ width: `${pct}%` }} />
          </div>

          <KpiTiles columns={3} tiles={executionTiles} />
        </div>
      ) : null}

      <div className="ad-res-head">
        <h2 className="ad-res-h2">{copy.NEW_stuck}</h2>
      </div>

      <DataTable
        compact
        heads={[copy.NEW_familyHead, copy.NEW_stuckSince, ""]}
        rows={stuckRows}
        rowTestIds={(data?.stuck ?? []).map(() => "mf-ad-results-stuck-row")}
        empty={<div className="ad-res-empty">{copy.NEW_stuckEmpty}</div>}
      />

      {dialog ? (
        <>
          <div className="ad-res-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            className="ad-res-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={titleId} className="ad-h2">
              {dialog.kind === "rebuild" ? copy.NEW_rebuild : copy.NEW_release}
            </h2>

            {dialog.kind === "release" ? (
              <div className="ad-res-empty">{dialog.accountLabel}</div>
            ) : (
              <>
                <div>
                  <label htmlFor={scopeId} className="ad-lbl">
                    {copy.NEW_scope}
                  </label>
                  <select
                    id={scopeId}
                    className="ad-inp ad-res-field-inp"
                    value={scope}
                    onChange={(event) =>
                      setScope(event.target.value === "family" ? "family" : "all")
                    }
                  >
                    <option value="all">{copy.NEW_all}</option>
                    <option value="family">{copy.NEW_family}</option>
                  </select>
                </div>

                {scope === "family" ? (
                  <div>
                    <label htmlFor={accountInputId} className="ad-lbl">
                      {copy.NEW_account}
                    </label>
                    <input
                      id={accountInputId}
                      type="text"
                      className="ad-inp ad-res-field-inp"
                      value={accountId}
                      onChange={(event) => setAccountId(event.target.value)}
                    />
                  </div>
                ) : null}
              </>
            )}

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

            <div className="ad-res-dlg-actions">
              <button
                type="button"
                className="ad-btn ad-btn-o ad-btn-s"
                data-clickable=""
                data-effect="cancel-results-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ad-btn ad-btn-s"
                disabled={submitting}
                data-clickable=""
                data-effect="confirm-results-dialog"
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
