import { AlertTriangle, Check, ExternalLink, Info, Link2, X } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { NoteThisButton } from "@/components/journal/NoteThisButton";
import { dismissMissing, markSubmitted } from "./api";
import styles from "./FixDrawer.module.css";
import { folioHealthCopy as copy } from "./folioHealthCopy";
import { fixSteps } from "./steps";
import type { FixContext, HealthRow } from "./types";

export interface FixDrawerProps {
  row: HealthRow | null;
  context: FixContext;
  onClose: () => void;
  onSubmitted?: (folioId: string, check: string) => void;
}

export function FixDrawer({ row, context, onClose, onSubmitted }: FixDrawerProps) {
  const titleId = useId();
  const containerRef = useRef<HTMLDivElement>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [showKycSteps, setShowKycSteps] = useState(false);

  useEffect(() => {
    setError(null);
    setSaving(false);
    setShowKycSteps(false);
  }, [row?.id, row?.check]);

  useEffect(() => {
    if (!row) return;
    previousFocusRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    containerRef.current?.focus();
    const handleDocKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleDocKeyDown);
    return () => {
      document.removeEventListener("keydown", handleDocKeyDown);
      previousFocusRef.current?.focus();
    };
  }, [row, onClose]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 4000);
    return () => window.clearTimeout(timer);
  }, [toast]);

  const handleSubmit = async () => {
    if (!row || saving) return;
    setSaving(true);
    setError(null);
    try {
      await markSubmitted(row.folio_id, row.check);
      const firstName = context.memberName.trim().split(/\s+/)[0] || row.member_name.trim().split(/\s+/)[0];
      setToast(copy.submitted(firstName));
      onSubmitted?.(row.folio_id, row.check);
    } catch {
      setError(copy.saveError);
    } finally {
      setSaving(false);
    }
  };

  const handleSold = async () => {
    if (!row || saving) return;
    setSaving(true);
    setError(null);
    try {
      await dismissMissing(row.folio_id);
      onSubmitted?.(row.folio_id, row.check);
      onClose();
    } catch {
      setError(copy.saveError);
    } finally {
      setSaving(false);
    }
  };

  const handleContainerKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      onClose();
    }
  };

  const toastNode = toast ? (
    <div data-testid="mf-fh-toast" role="status" className={styles.toast}>
      <Check size={16} aria-hidden="true" />
      <span>{toast}</span>
    </div>
  ) : null;

  if (!row) return toastNode;

  const isKyc = row.check === "kyc_action";
  const isMissing = row.check === "missing_from_statement";
  const isDialog = isKyc || isMissing;
  const plan = fixSteps(row.check, context);
  const sub = copy.drawerSub(context.fundName, row.folio_masked, context.memberName);

  return (
    <>
      <div className={styles.overlay} onClick={onClose} aria-hidden="true" />
      <div
        ref={containerRef}
        tabIndex={-1}
        data-testid="mf-fh-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={isDialog ? styles.dialog : styles.drawer}
        onKeyDown={handleContainerKeyDown}
      >
        <div className={styles.header}>
          <div>
            <h2 id={titleId} className={styles.title}>{plan.title}</h2>
            <div className={styles.sub}>{sub}</div>
          </div>
          <button
            type="button"
            data-testid="mf-fh-drawer-close"
            data-clickable
            data-effect="close"
            aria-label={copy.close}
            className={styles.closeBtn}
            onClick={onClose}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        {isKyc ? (
          <>
            <div className={styles.compareGrid}>
              <div className={styles.compareCard}>
                <div className={styles.xsMuted}>{copy.kycCasTitle}</div>
                <div className={styles.compareValue}>{copy.kycCasValue}</div>
                <div className={styles.compareDetail}>{copy.kycCasDetail}</div>
              </div>
              <div className={`${styles.compareCard} ${styles.compareCardInfo}`}>
                <div className={styles.xsMuted}>{copy.kycMfcTitle}</div>
                <div className={styles.compareValueWarn}>{copy.kycMfcValue}</div>
                <div className={styles.compareDetail}>{copy.kycMfcDetail}</div>
              </div>
            </div>
            <div className={styles.bannerWarn}>
              <AlertTriangle size={16} aria-hidden="true" />
              <span>{copy.kycWarning}</span>
            </div>
            <div className={styles.bodySmall}>
              {copy.kycUpdate}{" "}
              <button
                type="button"
                data-clickable
                data-effect="toggle-steps"
                className={styles.inlineLink}
                onClick={() => setShowKycSteps(prev => !prev)}
              >
                {copy.steps}
              </button>
            </div>
            {showKycSteps && plan.steps.map((step, index) => (
              <div key={index} data-testid="mf-fh-drawer-step" className={styles.stepRow}>
                <span className={styles.stepNum} aria-hidden="true">{index + 1}</span>
                <span className={styles.stepText}>{step}</span>
              </div>
            ))}
            {error && <div role="alert" className={styles.errorAlert}>{error}</div>}
            <div className={styles.dialogFooter}>
              <button
                type="button"
                data-clickable
                data-effect="close"
                className={styles.ghostBtn}
                onClick={onClose}
              >
                {copy.close}
              </button>
              <button
                type="button"
                data-testid="mf-fh-submit"
                data-clickable
                data-effect="submit-fix"
                disabled={saving}
                className={styles.primaryBtn}
                onClick={handleSubmit}
              >
                {copy.submit}
              </button>
            </div>
          </>
        ) : isMissing ? (
          <>
            <div>
              <div className={styles.factRow}>
                <span className={styles.factRowLabel}>{copy.lastSeen}</span>
                <span className={styles.factRowValue}>{row.detail_secondary ?? copy.missingLastSeen}</span>
              </div>
              <div className={styles.factRow}>
                <span className={styles.factRowLabel}>{copy.notIn}</span>
                <span className={styles.factRowValue}>{copy.missingNotIn}</span>
              </div>
            </div>
            {plan.intro && (
              <div className={styles.likelyText}>
                {plan.intro.startsWith("Most likely:") ? (
                  <>
                    <b>Most likely:</b>
                    {plan.intro.slice("Most likely:".length)}
                  </>
                ) : (
                  plan.intro
                )}
              </div>
            )}
            {plan.steps.map((step, index) => {
              const nominationMarker = " choose Nomination.";
              const markerIdx = step.indexOf(nominationMarker);
              return (
                <div key={index} data-testid="mf-fh-drawer-step" className={styles.stepRow}>
                  <span className={styles.stepNum} aria-hidden="true">{index + 1}</span>
                  <span className={styles.stepText}>
                    {markerIdx >= 0 ? (
                      <>
                        {step.slice(0, markerIdx)} choose <b>Nomination</b>.
                      </>
                    ) : (
                      step
                    )}
                  </span>
                </div>
              );
            })}
            {error && <div role="alert" className={styles.errorAlert}>{error}</div>}
            <div className={styles.dialogFooter}>
              <button
                type="button"
                data-testid="mf-fh-sold"
                data-clickable
                data-effect="dismiss-missing"
                disabled={saving}
                className={styles.ghostBtn}
                onClick={handleSold}
              >
                {copy.sold}
              </button>
              <button
                type="button"
                data-testid="mf-fh-submit"
                data-clickable
                data-effect="submit-fix"
                disabled={saving}
                className={styles.primaryBtn}
                onClick={handleSubmit}
              >
                {copy.submit}
              </button>
            </div>
          </>
        ) : (
          <>
            {plan.intro && (
              <div className={styles.bannerInfo}>
                <Info size={16} aria-hidden="true" />
                <span>{plan.intro}</span>
              </div>
            )}
            {plan.steps.map((step, index) => {
              const nominationMarker = " choose Nomination.";
              const markerIdx = step.indexOf(nominationMarker);
              return (
                <div key={index} data-testid="mf-fh-drawer-step" className={styles.stepRow}>
                  <span className={styles.stepNum} aria-hidden="true">{index + 1}</span>
                  <span className={styles.stepText}>
                    {markerIdx >= 0 ? (
                      <>
                        {step.slice(0, markerIdx)} choose <b>Nomination</b>.
                      </>
                    ) : (
                      step
                    )}
                  </span>
                </div>
              );
            })}
            {plan.links.length > 0 && (
              <div className={styles.linksRow}>
                {plan.links.map(link => {
                  const testId = link.kind === "registrar" ? "mf-fh-registrar-link" : "mf-fh-mfc-link";
                  const Icon = link.kind === "registrar" ? ExternalLink : Link2;
                  const className = link.kind === "mfcentral"
                    ? `${styles.outlineBtn} ${styles.linkBtnInfo}`
                    : styles.outlineBtn;
                  if (link.href) {
                    return (
                      <a
                        key={link.kind}
                        href={link.href}
                        target="_blank"
                        rel="noopener noreferrer"
                        data-testid={testId}
                        className={className}
                      >
                        <Icon size={15} aria-hidden="true" />
                        <span>{link.label}</span>
                      </a>
                    );
                  }
                  return (
                    <button
                      key={link.kind}
                      type="button"
                      data-testid={testId}
                      data-clickable
                      data-effect="external-link"
                      aria-disabled="true"
                      className={className}
                    >
                      <Icon size={15} aria-hidden="true" />
                      <span>{link.label}</span>
                    </button>
                  );
                })}
              </div>
            )}
            {error && <div role="alert" className={styles.errorAlert}>{error}</div>}
            <div className={styles.drawerFooter}>
              <span className={styles.footerNote}>{copy.fixFooter}</span>
              <div className={styles.drawerFooterActions}>
                <NoteThisButton
                  label="Note what I did"
                  prefill={{
                    source: "folio_health",
                    links: [
                      { kind: "folio", targetId: row.folio_id, label: row.folio_masked },
                      { kind: "member", targetId: row.member_id, label: row.member_name },
                    ],
                  }}
                />
                <button
                  type="button"
                  data-testid="mf-fh-submit"
                  data-clickable
                  data-effect="submit-fix"
                  disabled={saving}
                  className={styles.primaryBtn}
                  onClick={handleSubmit}
                >
                  {copy.submit}
                </button>
              </div>
            </div>
          </>
        )}
      </div>
      {toastNode}
    </>
  );
}
