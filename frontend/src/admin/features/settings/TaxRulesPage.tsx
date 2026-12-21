import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { AdminPermissionError, AdminRequestError } from "../../lib/adminApi";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { Drawer } from "../../ui/Drawer";
import { ReasonField } from "../../ui/ReasonField";
import { formatAdminDate } from "./SettingDrawer";
import {
  approveTaxRules,
  changeTaxRules,
  DATE_FIELDS,
  fetchTaxRulesPage,
  inputText,
  rateLabel,
  rupeeLabel,
  sendBackTaxRules,
  sentValue,
  type RuleValue,
  type TaxRuleRow,
  type TaxRuleVersion,
  type TaxRulesPageData,
} from "./taxRulesApi";
import { taxRulesCopy as copy } from "./taxRulesCopy";
import "./settingsPage.css";

export interface TaxRulesPageProps {
  initialData?: TaxRulesPageData;
  me?: AdminMe;
}

const ALL_FIELDS = Object.keys(copy.fields);

function statusChip(status: string): string {
  return status === "active" ? "ufa-set-chip-pos" : status === "draft" || status === "approved" ? "ufa-set-chip-warn" : "ufa-set-chip-muted";
}
function errorText(error: unknown): string {
  if (error instanceof AdminPermissionError) return copy.errors.permission_denied;
  if (error instanceof AdminRequestError && error.detail && copy.errors[error.detail]) return copy.errors[error.detail];
  return copy.errors.default;
}

export function TaxRulesPage({ initialData, me }: TaxRulesPageProps) {
  const [data, setData] = useState<TaxRulesPageData | null>(initialData ?? null);
  const [loadError, setLoadError] = useState(false);
  const [open, setOpen] = useState<{ version: TaxRuleVersion; row: TaxRuleRow } | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [review, setReview] = useState<{ version: TaxRuleVersion; mode: "approve" | "send-back" } | null>(null);

  function load() {
    fetchTaxRulesPage()
      .then((res) => {
        setData(res);
        setLoadError(false);
      })
      .catch(() => setLoadError(true));
  }

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchTaxRulesPage()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) setLoadError(true);
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  const canEdit = Boolean(data?.can_edit);
  const canReview = Boolean(me?.permissions.includes("taxrules.approve"));

  return (
    <div>
      <div className="ufa-set-ph">
        <div>
          <h1 className="ufa-set-h1">{copy.title}</h1>
          <div className="ufa-set-sub">{copy.subtitle}</div>
        </div>
      </div>

      {data ? (
        <div className="ufa-set-note" data-testid="mf-ad-taxrules-note">
          {canEdit ? copy.noteOwner : copy.noteReadOnly}
        </div>
      ) : null}

      {!data && !loadError ? <div className="ufa-set-note" role="status">{copy.loading}</div> : null}
      {loadError ? <Banner tone="neg" role="alert">{copy.loadError}</Banner> : null}
      {statusMessage ? (
        <div className="ufa-set-status">
          <Banner tone="pos" role="status">{statusMessage}</Banner>
        </div>
      ) : null}
      {data && data.versions.length === 0 ? <Banner tone="info">{copy.empty}</Banner> : null}

      {data?.versions.map((version) => (
        <section
          key={`${version.tax_year}/${version.version_no}`}
          className="ufa-card ufa-tx-version"
          data-testid="mf-ad-taxrules-version"
          aria-label={version.version_label}
        >
          <div className="ufa-tx-card-head">
            <span className="ufa-tx-h3">
              {version.version_label} ·{" "}
              {version.effective_to
                ? copy.fromTo(formatAdminDate(version.effective_from), formatAdminDate(version.effective_to))
                : copy.from(formatAdminDate(version.effective_from))}
            </span>
            <span className={`ufa-chip ${statusChip(version.status)}`}>{copy.statusLabels[version.status] ?? version.status}</span>
          </div>
          {version.changed_by_owner ? (
            <div className="ufa-tx-note" data-testid="mf-ad-taxrules-owner-changed">
              <span className="ufa-chip ufa-set-chip-warn">{copy.ownerChanged}</span>
              {version.activated_by_name ? ` ${copy.changedBy}: ${version.activated_by_name}.` : null}
              {version.change_reason ? ` ${copy.reasonLabel}: “${version.change_reason}”` : null}
            </div>
          ) : version.approval_note ? (
            <div className="ufa-tx-note">
              {copy.note}: {version.approval_note}
            </div>
          ) : null}
          <DataTable
            compact
            heads={[...copy.headers]}
            rowTestIds={version.rows.map(() => "mf-ad-taxrules-row")}
            rows={version.rows.map((row) => {
              const editable = canEdit && version.status === "active";
              return [
                row.label,
                row.long_term_after_months ? copy.months(row.long_term_after_months) : copy.none,
                row.stcg_rate === null ? copy.slab : rateLabel(row.stcg_rate),
                row.ltcg_rate === null ? copy.slab : rateLabel(row.ltcg_rate),
                rupeeLabel(row.exemption_amount),
                <button
                  key="open"
                  type="button"
                  className="ufa-btn ufa-btn-o ufa-btn-s"
                  data-testid={editable ? "mf-ad-taxrules-change" : "mf-ad-taxrules-view"}
                  data-clickable=""
                  data-effect={editable ? "open-tax-rule-change" : "open-tax-rule"}
                  onClick={() => setOpen({ version, row })}
                >
                  {editable ? copy.change : copy.view}
                </button>,
              ];
            })}
          />
          {version.status === "draft" && canReview ? (
            <div className="ufa-tx-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-testid="mf-ad-taxrules-send-back"
                data-clickable=""
                data-effect="send-back-tax-rules"
                onClick={() => setReview({ version, mode: "send-back" })}
              >
                {copy.sendBack}
              </button>
              <button
                type="button"
                className="ufa-btn ufa-btn-s"
                data-testid="mf-ad-taxrules-approve"
                data-clickable=""
                data-effect="approve-tax-rules"
                onClick={() => setReview({ version, mode: "approve" })}
              >
                {copy.approve}
              </button>
            </div>
          ) : null}
        </section>
      ))}

      {open && data ? (
        <RuleDrawer
          version={open.version}
          row={open.row}
          editable={canEdit && open.version.status === "active"}
          editableFields={data.editable_fields}
          earliest={data.earliest_effective_from}
          onClose={() => setOpen(null)}
          onSaved={(label, from) => {
            setOpen(null);
            setStatusMessage(copy.saved(label, formatAdminDate(from)));
            load();
          }}
        />
      ) : null}

      {review ? (
        <ReviewDialog
          version={review.version}
          mode={review.mode}
          onClose={() => setReview(null)}
          onDone={() => {
            setReview(null);
            setStatusMessage(copy.reviewSaved);
            load();
          }}
        />
      ) : null}
    </div>
  );
}

interface RuleDrawerProps {
  version: TaxRuleVersion;
  row: TaxRuleRow;
  editable: boolean;
  editableFields: string[];
  earliest: string | null;
  onClose: () => void;
  onSaved: (label: string, from: string) => void;
}

function RuleDrawer({ version, row, editable, editableFields, earliest, onClose, onSaved }: RuleDrawerProps) {
  const fields = ALL_FIELDS.filter((field) => editableFields.includes(field));
  const values = row as unknown as Record<string, unknown>;
  const initial = Object.fromEntries(fields.map((field) => [field, inputText(field, values[field])]));
  const [texts, setTexts] = useState<Record<string, string>>(initial);
  const [effectiveFrom, setEffectiveFrom] = useState("");
  const [reason, setReason] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const baseId = useId();

  async function submit() {
    const changed: Record<string, RuleValue> = {};
    for (const field of fields) {
      if (texts[field] === initial[field]) continue;
      const value = sentValue(field, texts[field]);
      if (value === undefined) {
        setFormError(copy.errors.invalid_number);
        return;
      }
      changed[field] = value;
    }
    if (Object.keys(changed).length === 0) return setFormError(copy.errors.no_change);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(effectiveFrom)) return setFormError(copy.errors.date_required);
    if (!reason.trim()) return setFormError(copy.errors.reason_required);
    setSubmitting(true);
    setFormError(null);
    try {
      const result = await changeTaxRules(version, {
        changes: [{ tax_class: row.tax_class, bought_from: row.bought_from, bought_before: row.bought_before, values: changed }],
        effective_from: effectiveFrom,
        reason: reason.trim(),
      });
      onSaved(result.version_label, effectiveFrom);
    } catch (error) {
      setFormError(errorText(error));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Drawer title={row.label} onClose={onClose} closeLabel={copy.cancel} testId="mf-ad-taxrules-drawer">
      <div className="ufa-tx-note">
        {version.version_label} · {copy.statusLabels[version.status] ?? version.status}
      </div>
      {editable ? <div className="ufa-hint" data-testid="mf-ad-taxrules-owner-note">{copy.ownerApproves}</div> : null}
      <div className="ufa-set-form-grid">
        {fields.map((field) => {
          const id = `${baseId}-${field}`;
          return (
            <div key={field}>
              <label htmlFor={id} className="ufa-lbl">{copy.fields[field]}</label>
              <input
                id={id}
                type={DATE_FIELDS.has(field) ? "date" : "text"}
                inputMode={DATE_FIELDS.has(field) || field.endsWith("_section") ? undefined : "decimal"}
                className="ufa-inp ufa-set-inp"
                value={texts[field]}
                readOnly={!editable}
                data-testid={`mf-ad-taxrules-field-${field}`}
                onChange={(event) => setTexts({ ...texts, [field]: event.target.value })}
              />
            </div>
          );
        })}
      </div>
      {row.tax_class === "income" ? <div className="ufa-hint">{copy.incomeNote}</div> : null}
      {editable ? (
        <>
          <div className="ufa-hint">{copy.emptyHint}</div>
          <div>
            <label htmlFor={`${baseId}-from`} className="ufa-lbl">{copy.effectiveFrom}</label>
            <input
              id={`${baseId}-from`}
              type="date"
              min={earliest ?? undefined}
              className="ufa-inp ufa-set-inp"
              value={effectiveFrom}
              data-testid="mf-ad-taxrules-effective-from"
              onChange={(event) => setEffectiveFrom(event.target.value)}
            />
            {earliest ? <div className="ufa-hint">{copy.effectiveHint(formatAdminDate(earliest))}</div> : null}
          </div>
          <ReasonField
            value={reason}
            onChange={setReason}
            label={copy.reason}
            requiredLabel={copy.required}
            hint={copy.reasonHint}
            placeholder={copy.reasonExample}
            testId="mf-ad-taxrules-reason"
          />
          {formError ? <Banner tone="neg" role="alert">{formError}</Banner> : null}
          <div className="ufa-set-drw-footer">
            <button
              type="button"
              className="ufa-btn ufa-set-drw-submit"
              data-testid="mf-ad-taxrules-save"
              data-clickable=""
              data-effect="save-tax-rule-change"
              disabled={submitting}
              onClick={submit}
            >
              {copy.submit}
            </button>
            <button type="button" className="ufa-btn ufa-btn-o" data-clickable="" data-effect="close-drawer" onClick={onClose}>
              {copy.cancel}
            </button>
          </div>
        </>
      ) : null}
    </Drawer>
  );
}

interface ReviewDialogProps {
  version: TaxRuleVersion;
  mode: "approve" | "send-back";
  onClose: () => void;
  onDone: () => void;
}

function ReviewDialog({ version, mode, onClose, onDone }: ReviewDialogProps) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const titleId = useId();
  const returnFocus = useRef<HTMLElement | null>(typeof document === "undefined" ? null : (document.activeElement as HTMLElement | null));

  function close() {
    onClose();
    returnFocus.current?.focus?.();
  }
  function onKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.stopPropagation();
      close();
    }
  }
  async function confirm() {
    const trimmed = reason.trim();
    if (!trimmed) return setError(copy.errors.reason_required);
    setSubmitting(true);
    setError(null);
    try {
      if (mode === "approve") await approveTaxRules(version, trimmed);
      else await sendBackTaxRules(version, trimmed);
      onDone();
    } catch (err) {
      const ownDraft = (err instanceof AdminPermissionError || err instanceof AdminRequestError) && err.detail === "own_draft";
      setError(ownDraft ? copy.ownDraft : copy.reviewError);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <>
      <div className="ufa-tx-ov" aria-hidden="true" onClick={close} />
      <div role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1} className="ufa-tx-dlg" onKeyDown={onKeyDown}>
        <h2 id={titleId} className="ufa-h2">{mode === "approve" ? copy.approve : copy.sendBack}</h2>
        <ReasonField value={reason} onChange={setReason} label={copy.reviewReason} error={error} />
        <div className="ufa-tx-dlg-actions">
          <button type="button" className="ufa-btn ufa-btn-o" data-clickable="" data-effect="cancel-tax-dialog" onClick={close}>
            {copy.cancel}
          </button>
          <button type="button" className="ufa-btn" data-clickable="" data-effect="confirm-tax-dialog" disabled={submitting} onClick={confirm}>
            {copy.confirm}
          </button>
        </div>
      </div>
    </>
  );
}
