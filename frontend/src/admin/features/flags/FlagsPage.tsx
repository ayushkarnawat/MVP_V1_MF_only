import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { FlagCell, FlagRow } from "../../lib/adminModulesTypes";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { ReasonField } from "../../ui/ReasonField";
import { fetchFlags, proposeFlag } from "./flagsApi";
import { flagsCopy as copy } from "./flagsCopy";
import "./flagsPage.css";

type EnvKey = "local" | "staging" | "production";
const ENVS: EnvKey[] = ["local", "staging", "production"];

export interface FlagsPageProps {
  initialData?: FlagRow[];
  me?: AdminMe;
}

interface PendingFlagChange {
  flag: FlagRow;
  environment: EnvKey;
  cell: FlagCell;
}

export function FlagsPage({ initialData, me }: FlagsPageProps) {
  const [flags, setFlags] = useState<FlagRow[]>(initialData ?? []);
  const [pending, setPending] = useState<PendingFlagChange | null>(null);
  const [reason, setReason] = useState("");
  const [secondOwnerCode, setSecondOwnerCode] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const dialogTitleId = useId();
  const codeId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchFlags()
      .then((rows) => {
        if (active) setFlags(rows);
      })
      .catch(() => {
        if (active) setStatusMessage(copy.NEW_error);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  function openDialog(
    flag: FlagRow,
    environment: EnvKey,
    cell: FlagCell,
    button: HTMLButtonElement,
  ) {
    if (!cell.editable) return;
    if (me && me.environment !== environment) return;
    triggerRef.current = button;
    setPending({ flag, environment, cell });
    setReason("");
    setSecondOwnerCode("");
    setFormError(null);
  }

  function closeDialog() {
    setPending(null);
    setFormError(null);
    triggerRef.current?.focus();
  }

  function handleDialogKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closeDialog();
    }
  }

  async function handleConfirm() {
    if (!pending) return;
    const trimmedReason = reason.trim();
    const trimmedCode = secondOwnerCode.trim();
    const needsCode = pending.environment === "production";

    if (!trimmedReason || (needsCode && !trimmedCode)) {
      setFormError(copy.NEW_error);
      return;
    }

    setSubmitting(true);
    setFormError(null);
    try {
      await proposeFlag({
        key: pending.flag.key,
        environment: pending.environment,
        on: !pending.cell.on,
        allow_list: [],
        reason: trimmedReason,
        ...(needsCode ? { second_owner_code: trimmedCode } : {}),
      });
      setFlags((prev) =>
        prev.map((item) =>
          item.key === pending.flag.key
            ? {
                ...item,
                cells: {
                  ...item.cells,
                  [pending.environment]: {
                    ...item.cells[pending.environment],
                    on: !pending.cell.on,
                  },
                },
              }
            : item,
        ),
      );
      setStatusMessage(copy.NEW_saved);
      closeDialog();
    } catch {
      setFormError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  const tableRows = flags.map((flag) => [
    <div key="feat">
      <b>{flag.label}</b>
      <div className="ufa-flg-note">{flag.note}</div>
    </div>,
    ...ENVS.map((env) => {
      const cell = flag.cells[env];
      return (
        <button
          key={env}
          type="button"
          role="switch"
          aria-checked={cell.on}
          aria-disabled={!cell.editable}
          aria-label={`${flag.label} (${env})`}
          data-testid="mf-ad-flags-switch"
          data-clickable=""
          data-effect="toggle-flag"
          className={`ufa-sw${cell.on ? "" : " is-off"}${cell.editable ? "" : " is-dis"}`}
          onClick={(e) => openDialog(flag, env, cell, e.currentTarget)}
        />
      );
    }),
    <span key="lc" className="ufa-flg-meta">
      {flag.last_change}
    </span>,
  ]);

  return (
    <div>
      <div className="ufa-flg-ph">
        <div>
          <h1 className="ufa-flg-h1">{copy.title}</h1>
          <div className="ufa-flg-sub">{copy.subtitle}</div>
        </div>
      </div>

      {statusMessage ? (
        <div className="ufa-flg-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      <DataTable compact heads={[...copy.headers]} rows={tableRows} />

      <div className="ufa-flg-ban">
        <Banner tone="warn">{copy.productionNote}</Banner>
      </div>

      {pending ? (
        <>
          <div className="ufa-flg-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={dialogTitleId}
            tabIndex={-1}
            className="ufa-flg-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={dialogTitleId} className="ufa-h2">
              {pending.flag.label}
            </h2>

            {pending.environment === "production" ? (
              <div>
                <label htmlFor={codeId} className="ufa-lbl">
                  {copy.NEW_secondOwnerCode}
                </label>
                <input
                  id={codeId}
                  type="text"
                  className="ufa-inp ufa-flg-inp"
                  value={secondOwnerCode}
                  onChange={(e) => setSecondOwnerCode(e.target.value)}
                />
              </div>
            ) : null}

            <ReasonField
              value={reason}
              onChange={setReason}
              label={copy.NEW_reason}
              error={formError}
            />

            <div className="ufa-flg-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o"
                data-clickable=""
                data-effect="cancel-flag-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn"
                data-clickable=""
                data-effect="confirm-flag-dialog"
                disabled={submitting}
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
