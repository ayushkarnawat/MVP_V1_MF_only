import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import { formatTemplate } from "./vaultLogic";
import type { RequestStatusBannerProps } from "./vaultTypes";

export function RequestStatusBanner({
  request, onCasImport, onRequestDetails,
  cas,
  getHeldFile,
  setPendingImportFile,
  navigateToImport,
}: RequestStatusBannerProps) {
  if (!request && !cas) return null;

  const requestBannerClass =
    request?.state === "overdue"
      ? `${styles.ban} ${styles.banW}`
      : request?.state === "arrived"
        ? `${styles.ban} ${styles.banP}`
        : `${styles.ban} ${styles.banI}`;

  async function handleImportCas() {
    if (onCasImport) { onCasImport(); return; }
    if (!cas || !getHeldFile || !setPendingImportFile || !navigateToImport) return;
    const file = await getHeldFile(cas.id);
    setPendingImportFile(file);
    navigateToImport();
  }

  return (
    <>
      {request && (
        <div data-testid="mf-vault-request-banner" className={requestBannerClass}>
          <div>
            <div className={styles.banTitle}>{request.title}</div>
            <div className={styles.banDetail}>{request.detail}</div>
            {onRequestDetails && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={onRequestDetails}>{vaultCopy.view}</button>}
          </div>
        </div>
      )}
      {cas && (
        <div data-testid="mf-vault-cas-banner" className={`${styles.ban} ${styles.banW}`}>
          <div>
            <div className={styles.banTitle}>
              {formatTemplate(vaultCopy.casTitle, { Registrar: cas.registrar })}
            </div>
            <div className={styles.banDetail}>{cas.detail}</div>
          </div>
          <div className={styles.actions}>
            <button
              type="button"
              data-testid="mf-vault-cas-import"
              data-clickable=""
              data-effect="navigate"
              className={styles.btn}
              onClick={handleImportCas}
            >
              {vaultCopy.importIt}
            </button>
          </div>
        </div>
      )}
    </>
  );
}
