import { useEffect, useState } from "react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultTutorialCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { RequestPlanDrawerProps } from "./vaultTypes";

function toRegistrarSlug(registrar: string): "cams" | "kfintech" {
  return registrar === "CAMS" ? "cams" : "kfintech";
}

export function RequestPlanDrawer({
  data, onClose, onWatchTutorial,
  copyText,
  openRegistrar,
  createRequest,
  onMakeAutomatic,
}: RequestPlanDrawerProps) {
  const [selectedByFolio, setSelectedByFolio] = useState<Record<string, boolean>>(() => {
    const initial: Record<string, boolean> = {};
    for (const group of data.groups) {
      for (const folio of group.folios) {
        initial[folio.id] = folio.selected;
      }
    }
    return initial;
  });
  const [submitError, setSubmitError] = useState<string | null>(
    data.error ? vaultCardBCopy.errors[data.error] : null,
  );
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const next: Record<string, boolean> = {};
    for (const group of data.groups) {
      for (const folio of group.folios) {
        next[folio.id] = folio.selected;
      }
    }
    setSelectedByFolio(next);
  }, [data.groups]);

  useEffect(() => {
    setSubmitError(data.error ? vaultCardBCopy.errors[data.error] : null);
  }, [data.error]);

  const periodLabel =
    data.period_from || data.period_to
      ? `${data.period_from ?? ""} – ${data.period_to ?? ""}`.trim()
      : vaultCardBCopy.inception;

  const hasAnySelected = data.groups.some(g => g.slug !== null && g.folios.some(f => selectedByFolio[f.id]));

  const handleRequested = async () => {
    if (!hasAnySelected || submitting) return;
    setSubmitError(null);
    setSubmitting(true);
    try {
      for (const group of data.groups) {
        const folioIds = group.folios.filter(f => selectedByFolio[f.id]).map(f => f.id);
        if (folioIds.length === 0 || group.slug === null) continue;
        await createRequest({
          member_id: data.member_id,
          registrar: toRegistrarSlug(group.registrar),
          folio_ids: folioIds,
          period_from: data.period_from,
          period_to: data.period_to,
        });
      }
      onMakeAutomatic();
    } catch {
      setSubmitError(vaultCardBCopy.errors.request_failed);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.drawerBackdrop}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="mf-vault-plan-title"
        className={styles.drawer}
      >
        <div className={styles.dlgHeader}>
          <h2 id="mf-vault-plan-title" className={styles.dlgTitle}>
            {vaultCardBCopy.requestTitle}
          </h2>
          <p className={styles.dlgSub}>{vaultCardBCopy.requestSubtitle}</p>
        </div>

        <div className={styles.sourceSub}>
          {vaultCardBCopy.for}: <strong>{data.member_name}</strong> · {periodLabel}
        </div>

        <div className={styles.ban + " " + styles.banI}>
          <div className={styles.banDetail}>
            {data.forwarding_enabled ? vaultCardBCopy.forwardingOn : vaultCardBCopy.forwardingOff}
          </div>
        </div>

        {submitError && (
          <div role="alert" className={styles.errorBan}>
            {submitError}
          </div>
        )}

        {data.groups.map(group => {
          const selectedFolios = group.folios.filter(f => selectedByFolio[f.id]);
          const selectedNumbers = selectedFolios.map(f => f.number).join(", ");
          const slug = toRegistrarSlug(group.registrar);

          return (
            <section
              key={group.registrar}
              data-testid="mf-vault-plan-group"
              className={styles.planGroup}
            >
              <div className={styles.planGroupHeader}>
                <div className={styles.sourceTitle}>{group.registrar}</div>
                <div className={styles.actions}>
                  <button
                    type="button"
                    data-testid="mf-vault-copy-folios"
                    data-clickable=""
                    data-effect="open"
                    className={`${styles.btnSecondary} ${styles.btnSm}`}
                    disabled={selectedFolios.length === 0}
                    onClick={() => void copyText(selectedNumbers)}
                  >
                    {vaultCardBCopy.copyFolios}
                  </button>
                  <button
                    type="button"
                    data-testid="mf-vault-open-registrar"
                    data-clickable=""
                    data-effect="navigate"
                    className={`${styles.btn} ${styles.btnSm}`}
                    disabled={group.slug === null || group.url === null}
                    onClick={() => openRegistrar(slug)}
                  >
                    {formatTemplate(vaultCardBCopy.openRegistrar, { Registrar: group.registrar })}
                  </button>
                </div>
              </div>

              <div className={styles.folioList}>
                {group.folios.map(folio => (
                  <label key={folio.id} className={styles.folioItem}>
                    <input
                      type="checkbox"
                      disabled={group.slug === null}
                      checked={Boolean(selectedByFolio[folio.id])}
                      onChange={e =>
                        setSelectedByFolio(prev => ({ ...prev, [folio.id]: e.target.checked }))
                      }
                    />
                    <span>{folio.label}</span>
                  </label>
                ))}
              </div>

              {group.limitation && <p className={styles.noteMuted}>{group.limitation}</p>}
              {group.registrar === "CAMS" && onWatchTutorial && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={onWatchTutorial}>{vaultCardBCopy.tutorial}</button>}
              {group.registrar === "KFintech" && (
                <ol className={styles.transcriptList}>
                  {[
                    formatTemplate(vaultTutorialCopy.request, { registrar: "KFintech" }),
                    vaultTutorialCopy.fillForm.kfintech,
                    formatTemplate(vaultTutorialCopy.inbox, { registrar: "KFintech" }),
                    vaultTutorialCopy.forwardingHelp,
                  ].map(step => (
                    <li key={step} className={styles.transcriptItem}>
                      {step}
                    </li>
                  ))}
                </ol>
              )}
            </section>
          );
        })}

        <div className={styles.dlgFooter}>
          {onClose && <button type="button" data-clickable="" data-effect="close" className={styles.btnSecondary} onClick={onClose}>{vaultCardBCopy.close}</button>}
          <button
            type="button"
            data-testid="mf-vault-requested"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            disabled={!hasAnySelected || submitting}
            onClick={() => void handleRequested()}
          >
            {vaultCardBCopy.requested}
          </button>
        </div>
      </div>
    </div>
  );
}
