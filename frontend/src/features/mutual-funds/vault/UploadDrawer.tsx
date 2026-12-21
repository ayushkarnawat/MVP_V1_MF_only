import { ApiError } from "../../../lib/apiClient";
import { VaultConsentContent } from "./VaultConsentContent";
import { useEffect, useId, useRef, useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy } from "./vaultCopy";
import { formatTemplate, kindLabel } from "./vaultLogic";
import type {
  UploadDrawerProps,
  VaultKind,
  VaultUploadFile,
  VaultUploadSubmission,
} from "./vaultTypes";

interface LocalUploadItem extends VaultUploadFile {
  rawFile?: File;
  period_from: string; period_to: string;
  password: string;
  remember: boolean;
}

const KIND_OPTIONS: VaultKind[] = [
  "soa",
  "gains",
  "confirmation",
  "form",
  "kyc_ack",
  "nomination_ack",
  "other",
];

function toLocalItem(file: VaultUploadFile, rawFile?: File): LocalUploadItem {
  return {
    ...file,
    period_from: file.period.match(/^(\d{4}-\d{2}-\d{2}) to /)?.[1] ?? "",
    period_to: file.period.match(/(\d{4}-\d{2}-\d{2})$/)?.[1] ?? "",
    rawFile,
    password: "",
    remember: false,
  };
}

function uploadError(error: unknown): string {
  const code = error instanceof ApiError && typeof error.payload === "object" && error.payload !== null && "code" in error.payload ? String(error.payload.code) : "upload_failed";
  return vaultCardBCopy.errors[code as keyof typeof vaultCardBCopy.errors] ?? vaultCardBCopy.errors.upload_failed;
}
function isSavable(item: LocalUploadItem): boolean {
  if (item.result === "cas") return false;
  if (!item.member_id) return false;
  if (item.result === "locked" && !item.password.trim()) return false;
  return true;
}

interface DropZoneProps {
  onFiles: (files: File[]) => void;
}

function DropZone({ onFiles }: DropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    const dropped = Array.from(e.dataTransfer?.files ?? []);
    if (dropped.length > 0) {
      onFiles(dropped);
    }
  };

  return (
    <div
      data-testid="mf-vault-drop"
      className={styles.dropZone}
      onDragOver={e => e.preventDefault()}
      onDrop={handleDrop}
    >
      <div className={styles.dropZoneTitle}>{vaultCardBCopy.drop}</div>
      <div className={styles.dropZoneLimits}>{vaultCardBCopy.fileLimits}</div>
      <input
        ref={inputRef}
        type="file"
        multiple
        accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
        hidden
        onChange={e => {
          const picked = Array.from(e.target.files ?? []);
          if (picked.length > 0) {
            onFiles(picked);
          }
          e.target.value = "";
        }}
      />
      <button
        type="button"
        data-clickable=""
        data-effect="open"
        className={styles.btnSecondary}
        onClick={() => inputRef.current?.click()}
      >
        {vaultCardBCopy.choose}
      </button>
    </div>
  );
}

interface FileFieldsProps {
  item: LocalUploadItem;
  members: { id: string; name: string }[];
  onChange: (patch: Partial<LocalUploadItem>) => void;
}

function FileFields({ item, members, onChange }: FileFieldsProps) {
  return (
    <div className={styles.fieldGrid}>
      <label className={styles.field}>
        <span className={styles.fieldLabel}>{vaultCardBCopy.type}</span>
        <select
          data-testid="mf-vault-field-type"
          className={styles.inp}
          value={item.kind}
          onChange={e => onChange({ kind: e.target.value as VaultKind })}
        >
          {KIND_OPTIONS.map(k => (
            <option key={k} value={k}>
              {k === "other" ? vaultCardBCopy.otherDocument : kindLabel(k)}
            </option>
          ))}
        </select>
      </label>

      <label className={styles.field}>
        <span className={styles.fieldLabel}>{vaultCardBCopy.member}</span>
        <select
          data-testid="mf-vault-field-member"
          className={styles.inp}
          value={item.member_id ?? ""}
          onChange={e => onChange({ member_id: e.target.value || null })}
        >
          <option value="">—</option>
          {members.map(m => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
      </label>

      <label className={styles.field}>
        <span className={styles.fieldLabel}>{vaultCardBCopy.fund}</span>
        <input
          data-testid="mf-vault-field-fund"
          type="text"
          className={styles.inp}
          value={item.fund}
          onChange={e => onChange({ fund: e.target.value })}
        />
      </label>

      <fieldset data-testid="mf-vault-field-period" className={styles.field}>
        <legend className={styles.fieldLabel}>{vaultCardBCopy.period}</legend>
        <input aria-label={vaultCardBCopy.period} data-testid="mf-vault-period-from" type="date" className={styles.inp} value={item.period_from} max={item.period_to || undefined} onChange={e => onChange({ period_from: e.target.value })} />
        <input aria-label={vaultCardBCopy.period} data-testid="mf-vault-period-to" type="date" className={styles.inp} value={item.period_to} min={item.period_from || undefined} onChange={e => onChange({ period_to: e.target.value })} />
      </fieldset>
    </div>
  );
}

function FileReadCard({
  item,
  members,
  onChange,
}: {
  item: LocalUploadItem;
  members: { id: string; name: string }[];
  onChange: (patch: Partial<LocalUploadItem>) => void;
}) {
  return (
    <div data-testid="mf-vault-file" data-result={item.result} className={styles.fileCard}>
      <div className={styles.fileCardHeader}>
        <span className={styles.fileCardName}>{item.name}</span>
        <span className={`${styles.chip} ${item.result === "read" ? styles.chipPos : styles.chipWarn}`}>
          {item.result === "read" ? vaultCardBCopy.read : vaultCardBCopy.otherDocument}
        </span>
      </div>
      {item.result === "unreadable" && (
        <div>
          <div className={styles.sourceTitle}>
            {formatTemplate(vaultCardBCopy.unreadable, { file: item.name })}
          </div>
          <div className={styles.sourceSub}>{vaultCardBCopy.unreadableHelp}</div>
        </div>
      )}
      <FileFields item={item} members={members} onChange={onChange} />
    </div>
  );
}

function LockedFileCard({
  item,
  onChange,
}: {
  item: LocalUploadItem;
  onChange: (patch: Partial<LocalUploadItem>) => void;
}) {
  const passwordId = useId();
  const rememberId = useId();

  return (
    <div data-testid="mf-vault-file" data-result="locked" className={styles.fileCard}>
      <div className={styles.fileCardHeader}>
        <span className={styles.fileCardName}>
          {formatTemplate(vaultCardBCopy.locked, { file: item.name })}
        </span>
      </div>
      <div className={styles.sourceSub}>{vaultCardBCopy.passwordHint}</div>
      <label className={styles.field} htmlFor={passwordId}>
        <span className={styles.fieldLabel}>{vaultCardBCopy.password}</span>
        <input
          id={passwordId}
          data-testid="mf-vault-password"
          type="password"
          className={styles.inp}
          value={item.password}
          onChange={e => onChange({ password: e.target.value })}
        />
      </label>
      <label className={styles.checkRow} htmlFor={rememberId}>
        <input
          id={rememberId}
          data-testid="mf-vault-remember"
          type="checkbox"
          checked={item.remember}
          onChange={e => onChange({ remember: e.target.checked })}
        />
        <span>{vaultCardBCopy.remember}</span>
      </label>
    </div>
  );
}

function CasRefusalCard({
  item,
  onImportInstead,
}: {
  item: LocalUploadItem;
  onImportInstead: () => void;
}) {
  return (
    <div data-result="cas" className={styles.fileCard}>
      <div className={styles.fileCardHeader}>
        <span className={styles.fileCardName}>{item.name}</span>
        <span className={`${styles.chip} ${styles.chipInfo}`}>{vaultCardBCopy.casBadge}</span>
      </div>
      <div className={styles.sourceTitle}>{vaultCardBCopy.casTitle}</div>
      <div className={styles.sourceSub}>{vaultCardBCopy.casDetail}</div>
      <div>
        <button
          type="button"
          data-testid="mf-vault-import-instead"
          data-clickable=""
          data-effect="navigate"
          className={styles.btnSecondary}
          onClick={onImportInstead}
        >
          {vaultCardBCopy.importInstead}
        </button>
      </div>
      <div className={styles.disc}>{vaultCardBCopy.casFooter}</div>
    </div>
  );
}

function GapsFoundCard({
  filed,
  gaps,
  onRequestMissing,
}: {
  filed: string[];
  gaps: { folio_id: string; label: string }[];
  onRequestMissing: (folioIds: string[]) => void;
}) {
  return (
    <div className={styles.fileCard}>
      <div>
        <div className={styles.sourceTitle}>
          {formatTemplate(vaultCardBCopy.filed, { n: filed.length })}
        </div>
        <div className={styles.sourceSub}>{vaultCardBCopy.filedSubtitle}</div>
      </div>
      <ul className={styles.consentList}>
        {filed.map(line => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      {gaps.length > 0 && (
        <div data-testid="mf-vault-gaps" className={styles.ban + " " + styles.banI}>
          <div>
            <div className={styles.banTitle}>
              {formatTemplate(vaultCardBCopy.gaps, { n: gaps.length })}
            </div>
            <ul className={styles.consentList}>
              {gaps.map(g => (
                <li key={g.folio_id}>{g.label}</li>
              ))}
            </ul>
          </div>
          <button
            type="button"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            onClick={() => onRequestMissing(gaps.map(g => g.folio_id))}
          >
            {formatTemplate(vaultCardBCopy.requestMissing, { n: gaps.length })}
          </button>
        </div>
      )}
    </div>
  );
}

export function UploadDrawer({
  data,
  members,
  onRead,
  onSave,
  onConsent, onClose, consentContent,
  onRequestMissing,
  setPendingImportFile,
  navigateToImport,
}: UploadDrawerProps) {
  const [items, setItems] = useState<LocalUploadItem[]>(() => data.files.map(f => toLocalItem(f)));
  const [consentChecked, setConsentChecked] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const consentCheckboxId = useId();

  useEffect(() => {
    setItems(data.files.map(f => toLocalItem(f)));
  }, [data.files]);

  useEffect(() => { setConsentChecked(false); }, [consentContent]);

  const handleFiles = async (files: File[]) => {
    setLocalError(null);
    for (const file of files) {
      try {
        const parsed = await onRead(file);
        setItems(prev => [...prev, toLocalItem(parsed, file)]);
      } catch (error) { setLocalError(uploadError(error)); }
    }
  };

  const updateItem = (id: string, patch: Partial<LocalUploadItem>) => {
    setItems(prev => prev.map(item => (item.id === id ? { ...item, ...patch } : item)));
  };

  const savableItems = items.filter(isSavable);
  const lockedItems = items.filter(item => item.result === "locked" && item.password.trim() && item.rawFile);
  const canSave = !data.consent_required && (savableItems.length > 0 || lockedItems.length > 0) && !items.some(item => item.period_from && item.period_to && item.period_from > item.period_to) && !submitting;

  const saveLabel = lockedItems.length ? vaultCardBCopy.unlock :
    savableItems.length === 1
      ? vaultCardBCopy.saveOne
      : savableItems.length > 1
        ? formatTemplate(vaultCardBCopy.saveMany, { n: savableItems.length })
        : vaultCardBCopy.save;

  const handleSave = async () => {
    if (!canSave) return;
    setSubmitting(true); setLocalError(null);
    try {
      if (lockedItems.length) {
        for (const item of lockedItems) {
          const reading = await onRead(item.rawFile!, item.password);
          setItems(previous => previous.map(current => current.id === item.id ? { ...current, ...reading, id: current.id, rawFile: current.rawFile } : current));
        }
        return;
      }
      const submissions: VaultUploadSubmission[] = savableItems.map(item => ({
        file: item.rawFile ?? new File([], item.name),
        kind: item.kind,
        member_id: item.member_id!,
        folio_id: item.folio_id,
        title: item.fund || item.name,
        period_from: item.period_from || null, period_to: item.period_to || null,
        ...(item.password ? { password: item.password } : {}),
        remember: item.remember,
      }));
      await onSave(submissions);
    } catch (error) {
      setLocalError(uploadError(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.drawerBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-upload-title"
        className={styles.drawer}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-upload-title" className={styles.dlgTitle}>
            {vaultCardBCopy.uploadTitle}
          </h2>
          <p className={styles.dlgSub}>{vaultCardBCopy.uploadSubtitle}</p>
        </div>

        {localError && <div role="alert">{localError}</div>}
        {data.error && (
          <div role="alert" className={styles.errorBan}>
            {vaultCardBCopy.errors[data.error]}
          </div>
        )}

        {data.consent_required ? (
          <div className={styles.fileCard}>
            {consentContent ? <VaultConsentContent content={consentContent} /> : <><div className={styles.sourceTitle}>{vaultCardBCopy.consentHeading}</div>
            <ul className={styles.consentList}>
              {vaultCardBCopy.consentPoints.map(point => (
                <li key={point}>{point}</li>
              ))}
            </ul></>}
            <label className={styles.checkRow} htmlFor={consentCheckboxId}>
              <input
                id={consentCheckboxId}
                type="checkbox"
                checked={consentChecked}
                onChange={e => setConsentChecked(e.target.checked)}
              />
              <span>{vaultCardBCopy.consentCheckbox}</span>
            </label>
            <div>
              <button
                type="button"
                data-clickable=""
                data-effect="open"
                className={styles.btn}
                disabled={!consentChecked}
                onClick={() => void onConsent("vault_storing")}
              >
                {vaultCardBCopy.consentContinue}
              </button>
            </div>
          </div>
        ) : data.filed.length > 0 ? (
          <GapsFoundCard
            filed={data.filed}
            gaps={data.gaps}
            onRequestMissing={onRequestMissing}
          />
        ) : (
          <>
            <DropZone onFiles={files => void handleFiles(files)} />

            {items.map(item => {
              if (item.result === "cas") {
                return (
                  <CasRefusalCard
                    key={item.id}
                    item={item}
                    onImportInstead={() => {
                      if (item.rawFile) {
                        setPendingImportFile(item.rawFile);
                      }
                      navigateToImport();
                    }}
                  />
                );
              }
              if (item.result === "locked") {
                return (
                  <LockedFileCard
                    key={item.id}
                    item={item}
                    onChange={patch => updateItem(item.id, patch)}
                  />
                );
              }
              return (
                <FileReadCard
                  key={item.id}
                  item={item}
                  members={members}
                  onChange={patch => updateItem(item.id, patch)}
                />
              );
            })}
          </>
        )}

        <div className={styles.dlgFooter}>
          {onClose && <button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={onClose}>{vaultCardBCopy.close}</button>}
          <button
            type="button"
            data-testid="mf-vault-save"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            disabled={!canSave}
            onClick={() => void handleSave()}
          >
            {saveLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
