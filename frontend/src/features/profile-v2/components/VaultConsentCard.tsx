import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Modal } from "@/components/Modal";
import {
  deleteVaultDocumentsNow,
  getVaultConsentStatus,
  withdrawVaultConsent,
  type VaultConsentStatusOut,
} from "@/features/mutual-funds/vault/vaultApi";

// Vault consent withdrawal (owner decision 3, 14 Dec 2026, "option A"): forwarding stops at once, the stored
// documents are kept 30 days unless the user deletes them now, then removed. The wording here is a draft for
// the owner's approval (it is not in the Vault consent text published from Admin).

type Key = "vault_storing" | "vault_forwarding";
type Dialog = { kind: "withdraw"; key: Key } | { kind: "delete" } | null;

const NAMES: Record<Key, string> = {
  vault_storing: "Keep documents in your Vault",
  vault_forwarding: "Receive documents by email",
};

const SECONDARY =
  "rounded-lg border border-[var(--ui-divider)] bg-[var(--ui-card)] px-3 py-1.5 text-xs font-medium text-[var(--ui-text)] disabled:cursor-not-allowed disabled:opacity-40 hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]";
const DANGER =
  "rounded-lg bg-[var(--neg-text)] px-4 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]";

// Dates are shown in India time, the user's day.
const dayFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata" });
function day(value: string): string {
  return dayFormat.format(new Date(value)).replace("Sept", "Sep");
}

function documentsWord(count: number): string {
  return count === 1 ? "1 document" : `${count} documents`;
}

function stateText(key: Key, status: VaultConsentStatusOut): string {
  const value = key === "vault_storing" ? status.storing : status.forwarding;
  if (key === "vault_storing" && status.on_hold) return "On hold after the change of head of family. Agree again in the Vault to use it.";
  if (value === "given") return "Agreed";
  if (value === "withdrawn") return status.withdrawn_at && key === "vault_storing" ? `Withdrawn ${day(status.withdrawn_at)}` : "Withdrawn";
  return "Not given";
}

export function VaultConsentCard() {
  const [status, setStatus] = useState<VaultConsentStatusOut | null>(null);
  const [dialog, setDialog] = useState<Dialog>(null);
  const requestRef = useRef(0);

  const load = useCallback(() => {
    const request = ++requestRef.current;
    getVaultConsentStatus()
      .then(next => {
        if (requestRef.current === request) setStatus(next);
      })
      .catch(() => {
        // The card is extra: a failure leaves the rest of the page as it was.
        if (requestRef.current === request) setStatus(null);
      });
  }, []);

  useEffect(() => {
    load();
    return () => {
      requestRef.current += 1;
    };
  }, [load]);

  if (!status || (status.storing === "none" && status.forwarding === "none")) return null;

  return (
    <section
      data-testid="vault-consents-card"
      className="rounded-[14px] border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-5 shadow-sm"
    >
      <h2 className="font-heading text-lg font-semibold text-[var(--ui-text)]">Vault consents</h2>
      <p className="mt-1 text-sm text-[var(--shell-text-body)]">
        What you agreed to for the Vault. You can take it back at any time.
      </p>
      <ul aria-label="Vault consents" className="mt-4 divide-y divide-[var(--ui-divider)]">
        {(Object.keys(NAMES) as Key[]).map(key => {
          const given = (key === "vault_storing" ? status.storing : status.forwarding) === "given";
          return (
            <li key={key} data-testid={`vault-consent-${key}`} className="flex flex-wrap items-center gap-3 py-3">
              <span className="min-w-0 flex-1">
                <span className="text-sm font-semibold text-[var(--ui-text)]">{NAMES[key]}</span>{" "}
                <span className="text-xs text-[var(--ui-text-muted)]">{stateText(key, status)}</span>
              </span>
              {given ? (
                <button type="button" className={SECONDARY} onClick={() => setDialog({ kind: "withdraw", key })}>
                  Withdraw
                </button>
              ) : null}
            </li>
          );
        })}
      </ul>
      {status.delete_after && status.documents_left > 0 ? (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--neg)] bg-[var(--neg-bg)] p-3">
          <p data-testid="vault-delete-after" className="text-sm text-[var(--ui-text)]">
            Your {status.documents_left === 1 ? "1 Vault document" : `${status.documents_left} Vault documents`} will be
            deleted for good on {day(status.delete_after)}. You can still download them from the Vault until then.
          </p>
          <button type="button" className={SECONDARY} onClick={() => setDialog({ kind: "delete" })}>
            Delete them now
          </button>
        </div>
      ) : null}

      {dialog?.kind === "withdraw" ? (
        <WithdrawDialog
          consent={dialog.key}
          onClose={() => setDialog(null)}
          onDone={next => {
            setStatus(next);
            setDialog(null);
          }}
        />
      ) : null}
      {dialog?.kind === "delete" ? (
        <DeleteNowDialog
          count={status.documents_left}
          onClose={() => setDialog(null)}
          onDone={() => {
            setStatus({ ...status, delete_after: null, documents_left: 0 });
            setDialog(null);
          }}
        />
      ) : null}
    </section>
  );
}

function Understand({ checked, onChange }: { checked: boolean; onChange: (value: boolean) => void }) {
  const id = useId();
  return (
    <label htmlFor={id} className="flex cursor-pointer items-start gap-3 text-sm text-[var(--ui-text)]">
      <input id={id} type="checkbox" checked={checked} onChange={e => onChange(e.target.checked)} className="mt-0.5" />
      <span>I understand my Vault documents will be deleted permanently.</span>
    </label>
  );
}

function Footer({ busy, canConfirm, label, onCancel, onConfirm }: {
  busy: boolean; canConfirm: boolean; label: string; onCancel: () => void; onConfirm: () => void;
}) {
  return (
    <div className="mt-6 flex justify-end gap-3">
      <button type="button" disabled={busy} onClick={onCancel} className={SECONDARY.replace("px-3 py-1.5 text-xs", "px-4 py-2 text-sm")}>
        Cancel
      </button>
      <button type="button" disabled={busy || !canConfirm} onClick={onConfirm} className={DANGER}>
        {label}
      </button>
    </div>
  );
}

function WithdrawDialog({ consent, onClose, onDone }: {
  consent: Key; onClose: () => void; onDone: (next: VaultConsentStatusOut) => void;
}) {
  const storing = consent === "vault_storing";
  const [deleteNow, setDeleteNow] = useState(false);
  const [understood, setUnderstood] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const name = useId();

  const confirm = async () => {
    if (busy) return;
    setBusy(true);
    setError(false);
    try {
      onDone(await withdrawVaultConsent(consent, storing && deleteNow));
    } catch {
      setError(true);
      setBusy(false);
    }
  };

  return (
    <Modal isOpen onClose={() => (busy ? undefined : onClose())} title={storing ? "Withdraw consent to keep documents?" : "Stop receiving documents by email?"}>
      <div className="space-y-4 text-sm leading-6 text-[var(--shell-text-body)]">
        <p>Email forwarding stops at once and your forwarding address stops working.</p>
        {storing ? (
          <>
            <p className="font-semibold text-[var(--neg-text)]">
              Withdrawing deletes your stored Vault documents permanently. This cannot be undone.
            </p>
            <fieldset className="space-y-2">
              <legend className="mb-1 font-semibold text-[var(--ui-text)]">When should we delete them?</legend>
              <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-[var(--ui-divider)] p-3 text-[var(--ui-text)]">
                <input type="radio" name={name} checked={!deleteNow} onChange={() => setDeleteNow(false)} />
                Keep them for 30 days so I can download a copy, then delete them
              </label>
              <label className="flex cursor-pointer items-center gap-3 rounded-lg border border-[var(--ui-divider)] p-3 text-[var(--ui-text)]">
                <input type="radio" name={name} checked={deleteNow} onChange={() => setDeleteNow(true)} />
                Delete them now
              </label>
            </fieldset>
            <p>You can agree again later from the Vault. Documents already deleted do not come back.</p>
            <Understand checked={understood} onChange={setUnderstood} />
          </>
        ) : (
          <p>Documents already in your Vault stay.</p>
        )}
        {error ? (
          <p role="alert" className="text-[var(--neg-text)]">
            Could not withdraw your consent. Please try again.
          </p>
        ) : null}
      </div>
      <Footer busy={busy} canConfirm={!storing || understood} label="Withdraw consent" onCancel={onClose} onConfirm={() => void confirm()} />
    </Modal>
  );
}

function DeleteNowDialog({ count, onClose, onDone }: { count: number; onClose: () => void; onDone: () => void }) {
  const [understood, setUnderstood] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  const confirm = async () => {
    if (busy) return;
    setBusy(true);
    setError(false);
    try {
      await deleteVaultDocumentsNow();
      onDone();
    } catch {
      setError(true);
      setBusy(false);
    }
  };

  return (
    <Modal isOpen onClose={() => (busy ? undefined : onClose())} title="Delete your Vault documents now?">
      <div className="space-y-4 text-sm leading-6 text-[var(--shell-text-body)]">
        <p className="font-semibold text-[var(--neg-text)]">
          This deletes {documentsWord(count)} permanently. This cannot be undone.
        </p>
        <Understand checked={understood} onChange={setUnderstood} />
        {error ? (
          <p role="alert" className="text-[var(--neg-text)]">
            Could not delete your documents. Please try again.
          </p>
        ) : null}
      </div>
      <Footer busy={busy} canConfirm={understood} label="Delete now" onCancel={onClose} onConfirm={() => void confirm()} />
    </Modal>
  );
}
