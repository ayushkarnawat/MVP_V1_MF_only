import { useEffect, useMemo, useState } from "react";
import { PlayCircle, X } from "lucide-react";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCopy, vaultTutorialCopy } from "./vaultCopy";
import { capitalizeName, formatTemplate } from "./vaultLogic";
import type { RequestPlanDrawerProps } from "./vaultTypes";

function toRegistrarSlug(registrar: string): "cams" | "kfintech" {
  return registrar === "CAMS" ? "cams" : "kfintech";
}

interface PeriodOption {
  key: string;
  label: string;
  from: string | null;
  to: string | null;
}

function buildPeriodOptions(periodFrom: string | null, periodTo: string | null): PeriodOption[] {
  const now = new Date();
  const fyStart = now.getMonth() >= 3 ? now.getFullYear() : now.getFullYear() - 1;
  const currentFy: PeriodOption = {
    key: "current-fy",
    label: `FY ${fyStart}-${String(fyStart + 1).slice(-2)}`,
    from: `${fyStart}-04-01`,
    to: `${fyStart + 1}-03-31`,
  };
  const prevFy: PeriodOption = {
    key: "prev-fy",
    label: `FY ${fyStart - 1}-${String(fyStart).slice(-2)}`,
    from: `${fyStart - 1}-04-01`,
    to: `${fyStart}-03-31`,
  };
  const options: PeriodOption[] = [
    { key: "inception", label: vaultCardBCopy.inception, from: null, to: null },
    currentFy,
    prevFy,
  ];
  if (
    (periodFrom || periodTo) &&
    !options.some(opt => opt.from === periodFrom && opt.to === periodTo)
  ) {
    options.push({
      key: "custom",
      label: `${periodFrom ?? ""} – ${periodTo ?? ""}`.trim(),
      from: periodFrom,
      to: periodTo,
    });
  }
  return options;
}

export function RequestPlanDrawer({
  data, members, onMemberChange, onClose, onWatchTutorial,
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

  const periodOptions = useMemo(
    () => buildPeriodOptions(data.period_from, data.period_to),
    [data.period_from, data.period_to],
  );
  const [periodKey, setPeriodKey] = useState<string>(() => {
    const match = buildPeriodOptions(data.period_from, data.period_to).find(
      opt => opt.from === data.period_from && opt.to === data.period_to,
    );
    return match?.key ?? "inception";
  });

  useEffect(() => {
    const match = periodOptions.find(
      opt => opt.from === data.period_from && opt.to === data.period_to,
    );
    setPeriodKey(match?.key ?? "inception");
  }, [data.period_from, data.period_to, periodOptions]);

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

  const activePeriod = periodOptions.find(opt => opt.key === periodKey) ?? periodOptions[0];
  const memberOptions = members && members.length > 0
    ? members
    : [{ id: data.member_id, name: data.member_name }];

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
          period_from: activePeriod.from,
          period_to: activePeriod.to,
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
        <div className={styles.drawerHeaderRow}>
          <div className={styles.dlgHeader}>
            <h2 id="mf-vault-plan-title" className={styles.dlgTitle}>
              {vaultCardBCopy.requestTitle}
            </h2>
            <p className={styles.dlgSub}>{vaultCardBCopy.requestSubtitle}</p>
          </div>
          {onClose && (
            <button
              type="button"
              data-clickable=""
              data-effect="close"
              className={styles.closeIconBtn}
              aria-label={vaultCardBCopy.close}
              onClick={onClose}
            >
              <X size={18} aria-hidden="true" />
            </button>
          )}
        </div>

        <div className={styles.planControls}>
          <span className={styles.planControlLabel}>{vaultCardBCopy.for}</span>
          <select
            aria-label={vaultCardBCopy.for}
            className={styles.inp}
            value={data.member_id}
            disabled={!onMemberChange || memberOptions.length <= 1}
            onChange={e => onMemberChange?.(e.target.value)}
          >
            {memberOptions.map(member => (
              <option key={member.id} value={member.id}>
                {capitalizeName(member.name)}
              </option>
            ))}
          </select>

          <span className={styles.planControlLabel}>{vaultCardBCopy.period}</span>
          <select
            aria-label={vaultCardBCopy.period}
            className={styles.inp}
            value={periodKey}
            onChange={e => setPeriodKey(e.target.value)}
          >
            {periodOptions.map(option => (
              <option key={option.key} value={option.key}>
                {option.label}
              </option>
            ))}
          </select>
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
                {group.registrar === "CAMS" && onWatchTutorial && (
                  <button
                    type="button"
                    data-clickable=""
                    data-effect="open"
                    className={styles.linkBtn}
                    onClick={onWatchTutorial}
                  >
                    <PlayCircle size={15} aria-hidden="true" />
                    {vaultCopy.watchHowItWorks}
                  </button>
                )}
              </div>

              <div className={styles.planFolioLine}>
                <span>{group.folios.map(f => f.label).join(" · ")}</span>
                <button
                  type="button"
                  data-testid="mf-vault-copy-folios"
                  data-clickable=""
                  data-effect="open"
                  className={styles.inlineLink}
                  disabled={selectedFolios.length === 0}
                  onClick={() => void copyText(selectedNumbers)}
                >
                  {vaultCardBCopy.copyFolios}
                </button>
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

              <div>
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

              {group.limitation && <p className={styles.noteMuted}>{group.limitation}</p>}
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
