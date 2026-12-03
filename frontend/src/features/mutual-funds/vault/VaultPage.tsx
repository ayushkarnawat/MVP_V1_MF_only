import { useEffect, useState } from "react";
import { DATA_AS_ON_LABEL } from "../../../lib/dataDates";
import { ActivityCard } from "./ActivityCard";
import { ByFolioTable } from "./ByFolioTable";
import { DocumentsTable } from "./DocumentsTable";
import { RequestStatusBanner } from "./RequestStatusBanner";
import { SetupCard } from "./SetupCard";
import { SourceCards } from "./SourceCards";
import { StorageCard } from "./StorageCard";
import styles from "./vault.module.css";
import { vaultCopy } from "./vaultCopy";
import type { VaultFilters, VaultPageProps, VaultView } from "./vaultTypes";

const VIEW_ORDER: VaultView[] = ["all", "by-folio", "uploaded", "created"];

export function VaultPage({ data, onUpload, onGetStatements, onRetry, ...actions }: VaultPageProps) {
  const [activeView, setActiveView] = useState<VaultView>(data.view);
  const [filters, setFilters] = useState<VaultFilters>(data.filters);

  useEffect(() => {
    setActiveView(data.view);
  }, [data.view]);

  useEffect(() => {
    setFilters(data.filters);
  }, [data.filters]);

  const viewDocuments = data.documents.filter(doc => {
    if (activeView === "uploaded") return doc.how_it_came === "Upload";
    if (activeView === "created") return doc.how_it_came === "Created" || doc.kind === "report";
    return true;
  });

  return (
    <div data-testid="mf-vault-page" className={styles.page}>
      <div className={styles.dateStrip}>
        <span>{DATA_AS_ON_LABEL} {data.as_of}</span>
        <span>·</span>
        <span>{data.family}</span>
      </div>

      <div className={styles.toolbar}>
        <div
          data-testid="mf-vault-view"
          data-view={activeView}
          role="group"
          aria-label={vaultCopy.title}
          className={styles.seg}
        >
          {VIEW_ORDER.map(view => (
            <button
              key={view}
              type="button"
              data-clickable=""
              data-effect="switch"
              aria-pressed={activeView === view}
              className={`${styles.segBtn} ${activeView === view ? styles.segBtnOn : ""}`}
              onClick={() => { setActiveView(view); actions.onViewChange?.(view); }}
            >
              {vaultCopy.views[view]}
            </button>
          ))}
        </div>

        <div className={styles.actions}>
          <button
            type="button"
            data-testid="mf-vault-upload"
            data-clickable=""
            data-effect="open"
            className={styles.btnSecondary}
            onClick={onUpload}
          >
            {vaultCopy.upload}
          </button>
          <button
            type="button"
            data-testid="mf-vault-get-statements"
            data-clickable=""
            data-effect="open"
            className={styles.btn}
            onClick={onGetStatements}
          >
            {vaultCopy.getStatements}
          </button>
        </div>
      </div>

      {data.state === "loading" && (
        <div role="status" className={styles.stateBox}>
          <div>{vaultCopy.loading}</div>
        </div>
      )}

      {data.state === "error" && (
        <div role="alert" className={styles.stateBox}>
          <div>{vaultCopy.error}</div>
          <button
            type="button"
            data-clickable=""
            data-effect="retry"
            className={styles.btnSecondary}
            onClick={onRetry}
          >
            {vaultCopy.retry}
          </button>
        </div>
      )}

      {data.state === "empty" && (
        <div className={styles.stateBox}>
          <div>{vaultCopy.empty}</div>
        </div>
      )}

      {data.state === "ready" && (
        <>
          <SourceCards data={data} accepting={actions.forwardingAccepting} onForwarding={actions.onForwarding} onRequests={actions.onRequestDetails ?? onGetStatements} />
          {actions.onWays && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={actions.onWays}>{vaultCopy.setupChange}</button>}

          {data.setup && <SetupCard setup={data.setup} onStep={index => index === 0 ? onUpload?.() : index === 1 ? onGetStatements?.() : actions.onForwarding?.()} />}

          {(data.request || data.cas) && (
            <RequestStatusBanner
              request={data.request ?? undefined} onCasImport={actions.onCasImport} onRequestDetails={actions.onRequestDetails}
              cas={data.cas ?? undefined}
            />
          )}

          {data.storage && <StorageCard storage={data.storage} onReview={actions.onStorageReview} />}

          {data.first_visit && (
            <section className={styles.cd}>
              <div className={styles.sourceTitle}>{vaultCopy.firstVisitTitle}</div>
              <div className={styles.sourceSub} style={{ marginTop: 4 }}>
                {vaultCopy.firstVisitDetail}
              </div>
              <div style={{ marginTop: 12 }}>
                <button
                  type="button"
                  data-clickable=""
                  data-effect="open"
                  className={styles.btn}
                  onClick={onUpload}
                >
                  {vaultCopy.uploadDocument}
                </button>
              </div>
            </section>
          )}

          {data.cas_help && (
            <section data-testid="mf-vault-looking-for-cas" className={`${styles.ban} ${styles.banI}`}>
              <div>
                <div className={styles.banTitle}>{vaultCopy.casHelpTitle}</div>
                <div className={styles.banDetail}>{vaultCopy.casHelpDetail}</div>
              </div>
              <button type="button" data-clickable="" data-effect="navigate" className={styles.btnSecondary} onClick={actions.onImport}>{vaultCopy.casHelpAction}</button>
            </section>
          )}

          {activeView === "created" && (
            <div className={`${styles.ban} ${styles.banI}`}>
              <div className={styles.banDetail}>{vaultCopy.createdLine}</div>
            </div>
          )}

          {activeView === "by-folio" ? (
            <ByFolioTable
              folios={data.folios}
              counts={data.counts}
              onRequest={id => actions.onRequestFolio ? actions.onRequestFolio(id) : onGetStatements?.()}
            />
          ) : (
            (data.documents.length > 0 || !data.first_visit) && (
              <DocumentsTable
                documents={viewDocuments}
                filters={filters}
                onFiltersChange={setFilters} onView={actions.onViewDocument} onDelete={actions.onDelete} renderReportActions={actions.renderReportActions}
              />
            )
          )}

          {data.activity.length > 0 && <ActivityCard items={data.activity} onAction={actions.onActivity} />}
        </>
      )}

      <div className={styles.disc}>{vaultCopy.standardLine}</div>
    </div>
  );
}
