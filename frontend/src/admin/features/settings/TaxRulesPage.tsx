import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { ReasonField } from "../../ui/ReasonField";
import { Segmented } from "../../ui/Segmented";
import {
  approveTaxRules,
  fetchTaxRules,
  sendBackTaxRules,
  type TaxRulesData,
} from "./taxRulesApi";
import { taxRulesCopy as copy } from "./taxRulesCopy";
import "./settingsPage.css";

export interface TaxRulesPageProps {
  initialData?: TaxRulesData;
  me?: AdminMe;
}

export function TaxRulesPage({ initialData, me }: TaxRulesPageProps) {
  const navigate = useNavigate();
  const [data, setData] = useState<TaxRulesData | null>(initialData ?? null);
  const [dialogMode, setDialogMode] = useState<"approve" | "send-back" | null>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const dialogTitleId = useId();
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (initialData) return;
    let active = true;
    fetchTaxRules()
      .then((res) => {
        if (active) setData(res);
      })
      .catch(() => {
        if (active) {
          setData({
            available: false,
            id: "",
            drafted_by: "",
            tax_year: "",
            rows: [],
            status: "not_available",
            case_count: 0,
            cases_pass: false,
          });
        }
      });
    return () => {
      active = false;
    };
  }, [initialData]);

  const canApprove = Boolean(
    data?.available &&
      me?.role === "reviewer" &&
      me.permissions.includes("taxrules.approve") &&
      me.id !== data.drafted_by,
  );

  function openDialog(mode: "approve" | "send-back", button: HTMLButtonElement) {
    triggerRef.current = button;
    setDialogMode(mode);
    setReason("");
    setReasonError(null);
  }

  function closeDialog() {
    setDialogMode(null);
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
    if (!data || !dialogMode) return;
    const trimmed = reason.trim();
    if (!trimmed) {
      setReasonError(copy.NEW_error);
      return;
    }
    setSubmitting(true);
    setReasonError(null);
    try {
      if (dialogMode === "approve") {
        await approveTaxRules(data.id, trimmed);
      } else {
        await sendBackTaxRules(data.id, trimmed);
      }
      setStatusMessage(copy.NEW_saved);
      closeDialog();
    } catch {
      setReasonError(copy.NEW_error);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="ufa-set-ph">
        <div>
          <h1 className="ufa-set-h1">{copy.title}</h1>
          <div className="ufa-set-sub">{copy.subtitle}</div>
        </div>
        {data?.available ? (
          <button
            type="button"
            className="ufa-btn ufa-btn-o ufa-btn-s"
            data-clickable=""
            data-effect="download-case-suite"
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
              <path d="M12 4v11M7 10l5 5 5-5M5 20h14" />
            </svg>
            {copy.caseSuite}
          </button>
        ) : null}
      </div>

      <Segmented
        value="tax-rules"
        onChange={(next) => {
          if (next === "settings") navigate("/admin/settings");
        }}
        items={[
          { value: "settings", label: copy.segments[0] },
          { value: "tax-rules", label: copy.segments[1] },
        ]}
      />

      {statusMessage ? (
        <div className="ufa-set-status">
          <Banner tone="pos" role="status">
            {statusMessage}
          </Banner>
        </div>
      ) : null}

      {!data || !data.available || data.status === "not_available" ? (
        <Banner tone="info">{copy.NEW_notAvailable}</Banner>
      ) : (
        <>
          <ol className="ufa-stepper">
            {copy.steps.map((label, index) => {
              const isDone = index === 0;
              const isCurrent = index === 1;
              return (
                <li
                  key={label}
                  data-testid="mf-ad-taxrules-step"
                  className="ufa-step-item"
                  aria-current={isCurrent ? "step" : undefined}
                >
                  <div className={`ufa-step${isCurrent ? " is-on" : isDone ? " is-dn" : ""}`}>
                    <i className="ufa-step-dot" aria-hidden="true">
                      {isDone ? (
                        <svg
                          viewBox="0 0 24 24"
                          width="12"
                          height="12"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        >
                          <path d="m5 12 5 5 9-10" />
                        </svg>
                      ) : (
                        index + 1
                      )}
                    </i>
                    <span>{label}</span>
                  </div>
                  {index < copy.steps.length - 1 ? (
                    <span className="ufa-stepline" aria-hidden="true" />
                  ) : null}
                </li>
              );
            })}
          </ol>

          <div className="ufa-tx-grid">
            <div className="ufa-card">
              <div className="ufa-tx-card-head">
                <span className="ufa-tx-h3">{copy.comparisonTitle}</span>
                <span className="ufa-chip ufa-set-chip-warn">{copy.waiting}</span>
              </div>
              <DataTable
                heads={[...copy.headers]}
                rows={data.rows.map((row) => {
                  const isChanged = Boolean(row[5] && row[5] !== "Same");
                  return [
                    row[0],
                    row[1],
                    isChanged && row[2] !== "—" ? <b>{row[2]}</b> : row[2],
                    isChanged && row[3] !== "—" ? <b>{row[3]}</b> : row[3],
                    row[4],
                    isChanged ? (
                      <span className="ufa-chip ufa-set-chip-info">{row[5]}</span>
                    ) : (
                      row[5]
                    ),
                  ];
                })}
              />
              <div className="ufa-tx-note">{copy.taxNote}</div>
            </div>

            <div className="ufa-card ufa-tx-panel">
              <div className="ufa-tx-h3">{copy.approvalTitle}</div>
              <div className="ufa-tx-body">{copy.approvalBody}</div>

              <div className="ufa-tx-rw">
                <span>{copy.draftedBy}</span>
                <span>
                  {copy.drafterName} <span className="ufa-chip ufa-set-chip-info">{copy.drafterRole}</span>
                </span>
              </div>
              <div className="ufa-tx-rw">
                <span>{copy.reviewer}</span>
                <span>
                  {copy.reviewerName} <span className="ufa-chip ufa-set-chip-warn">{copy.reviewerRole}</span>
                </span>
              </div>
              <div className="ufa-tx-rw">
                <span>{copy.suiteLabel}</span>
                <span>{copy.caseSuiteResult}</span>
              </div>

              <button
                type="button"
                data-testid="mf-ad-taxrules-approve"
                aria-disabled={!canApprove}
                className={`ufa-btn${canApprove ? "" : " ufa-btn-off"}`}
                data-clickable=""
                data-effect="approve-tax-rules"
                onClick={(e) => {
                  if (canApprove) openDialog("approve", e.currentTarget);
                }}
              >
                {copy.approve}
              </button>

              {me?.id === data.drafted_by && me?.role === "reviewer" ? (
                <div className="ufa-tx-note">{copy.NEW_ownDraft}</div>
              ) : null}

              <button
                type="button"
                data-testid="mf-ad-taxrules-send-back"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                data-clickable=""
                data-effect="send-back-tax-rules"
                onClick={(e) => openDialog("send-back", e.currentTarget)}
              >
                {copy.sendBack}
              </button>
            </div>
          </div>
        </>
      )}

      {dialogMode ? (
        <>
          <div className="ufa-tx-ov" aria-hidden="true" onClick={closeDialog} />
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby={dialogTitleId}
            tabIndex={-1}
            className="ufa-tx-dlg"
            onKeyDown={handleDialogKeyDown}
          >
            <h2 id={dialogTitleId} className="ufa-h2">
              {dialogMode === "approve" ? copy.approve : copy.sendBack}
            </h2>
            <ReasonField
              value={reason}
              onChange={setReason}
              label={copy.NEW_reason}
              error={reasonError}
            />
            <div className="ufa-tx-dlg-actions">
              <button
                type="button"
                className="ufa-btn ufa-btn-o"
                data-clickable=""
                data-effect="cancel-tax-dialog"
                onClick={closeDialog}
              >
                {copy.NEW_cancel}
              </button>
              <button
                type="button"
                className="ufa-btn"
                data-clickable=""
                data-effect="confirm-tax-dialog"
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
