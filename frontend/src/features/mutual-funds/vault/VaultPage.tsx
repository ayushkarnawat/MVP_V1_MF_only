import { useEffect, useState } from "react";
import { ChevronRight, FileText, Inbox, PlayCircle, Shield, Upload, CornerUpRight } from "lucide-react";
import { AppLink, paths, useMira } from "../../../shell";
import { ActivityCard } from "./ActivityCard";
import { ByFolioTable } from "./ByFolioTable";
import { DocumentsTable } from "./DocumentsTable";
import { RequestStatusBanner } from "./RequestStatusBanner";
import { SetupCard } from "./SetupCard";
import { SourceCards } from "./SourceCards";
import { StorageCard } from "./StorageCard";
import styles from "./vault.module.css";
import { vaultCardBCopy, vaultCopy } from "./vaultCopy";
import type { VaultFilters, VaultPageProps, VaultView } from "./vaultTypes";

const VIEW_ORDER: VaultView[] = ["all", "by-folio", "uploaded", "created"];

export function VaultPage({ data, onUpload, onGetStatements, onRetry, ...actions }: VaultPageProps) {
  const { status: miraStatus } = useMira();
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
      {/* No own data-date strip: the Mutual Funds frame already shows one above every tab. */}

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
          {miraStatus?.enabled && (
            <AppLink to={paths.mutualFunds.vaultPromises()} className={styles.btnSecondary}>
              Promise Book
            </AppLink>
          )}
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
        <section className={`${styles.cd} ${styles.firstVisitCard}`}>
          <span className={styles.firstVisitIcon} aria-hidden="true">
            <Shield size={26} />
          </span>
          <div className={styles.sourceTitle} style={{ marginTop: 16 }}>{vaultCopy.firstVisitTitle}</div>
          <div className={styles.firstVisitDetail}>{vaultCopy.empty}</div>
          {onUpload && (
            <button
              type="button"
              data-clickable=""
              data-effect="open"
              className={styles.btnSecondary}
              onClick={onUpload}
            >
              <Upload size={16} aria-hidden="true" />
              {vaultCopy.uploadDocument}
            </button>
          )}
        </section>
      )}

      {data.state === "ready" && (
        <>
          {!data.first_visit && (
            <SourceCards
              data={data}
              accepting={actions.forwardingAccepting}
              forwardingAddress={actions.forwardingAddress}
              onForwarding={actions.onForwarding}
              onRequests={actions.onRequestDetails ?? onGetStatements}
            />
          )}
          {!data.first_visit && actions.onWays && <button type="button" data-clickable="" data-effect="open" className={styles.btnSecondary} onClick={actions.onWays}>{vaultCopy.setupChange}</button>}

          {data.setup && <SetupCard setup={data.setup} onStep={index => index === 0 ? onUpload?.() : index === 1 ? (actions.onRequest ?? onGetStatements)?.() : actions.onForwarding?.()} />}

          {(data.request || data.cas) && (
            <RequestStatusBanner
              request={data.request ?? undefined} onCasImport={actions.onCasImport} onRequestDetails={actions.onRequestDetails}
              cas={data.cas ?? undefined}
            />
          )}

          {data.storage && <StorageCard storage={data.storage} onReview={actions.onStorageReview} />}

          {data.first_visit && (
            <>
              <section data-testid="mf-vault-first-visit-choices" className={styles.cd}>
                <div className={styles.headerRow}>
                  <div>
                    <div className={styles.sourceTitle}>{vaultCardBCopy.choiceTitle}</div>
                    <div className={styles.sourceSub} style={{ marginTop: 3 }}>
                      {vaultCopy.firstVisitChoiceSubtitle}
                    </div>
                  </div>
                  {actions.onWatchTutorial && (
                    <button
                      type="button"
                      data-clickable=""
                      data-effect="open"
                      className={styles.linkBtn}
                      onClick={actions.onWatchTutorial}
                    >
                      <PlayCircle size={15} aria-hidden="true" />
                      {vaultCopy.watchHowItWorks}
                    </button>
                  )}
                </div>

                <div className={styles.choiceGrid}>
                  <div className={styles.choiceCol}>
                    <div className={styles.sectionLabel}>{vaultCardBCopy.now}</div>
                    <button
                      type="button"
                      data-testid="mf-vault-choice-option"
                      data-route="R3"
                      data-clickable=""
                      data-effect="open"
                      className={styles.choiceCard}
                      onClick={onUpload}
                    >
                      <span className={styles.choiceTile} aria-hidden="true">
                        <FileText size={20} />
                      </span>
                      <div className={styles.choiceBody}>
                        <div className={styles.choiceTitleRow}>
                          <span className={styles.choiceTitle}>{vaultCardBCopy.uploadOption}</span>
                          <span className={`${styles.chip} ${styles.chipMuted}`}>R3</span>
                        </div>
                        <div className={styles.choiceDesc}>{vaultCardBCopy.uploadShortDescription}</div>
                      </div>
                      <ChevronRight size={18} className={styles.choiceChevron} aria-hidden="true" />
                    </button>

                    <button
                      type="button"
                      data-testid="mf-vault-choice-option"
                      data-route="R1"
                      data-clickable=""
                      data-effect="open"
                      className={styles.choiceCard}
                      onClick={actions.onRequest ?? onGetStatements}
                    >
                      <span className={styles.choiceTile} aria-hidden="true">
                        <CornerUpRight size={20} />
                      </span>
                      <div className={styles.choiceBody}>
                        <div className={styles.choiceTitleRow}>
                          <span className={styles.choiceTitle}>{vaultCardBCopy.requestOption}</span>
                          <span className={`${styles.chip} ${styles.chipMuted}`}>R1</span>
                        </div>
                        <div className={styles.choiceDesc}>{vaultCardBCopy.requestShortDescription}</div>
                      </div>
                      <ChevronRight size={18} className={styles.choiceChevron} aria-hidden="true" />
                    </button>
                  </div>

                  {data.forwarding_enabled && (
                    <div className={styles.choiceCol}>
                      <div className={styles.sectionLabel}>{vaultCardBCopy.automatic}</div>
                      <button
                        type="button"
                        data-testid="mf-vault-choice-option"
                        data-route="R2"
                        data-clickable=""
                        data-effect="open"
                        className={styles.choiceCard}
                        onClick={actions.onForwarding}
                      >
                        <span className={styles.choiceTile} aria-hidden="true">
                          <Inbox size={20} />
                        </span>
                        <div className={styles.choiceBody}>
                          <div className={styles.choiceTitleRow}>
                            <span className={styles.choiceTitle}>{vaultCardBCopy.forwardOption}</span>
                            <span className={`${styles.chip} ${styles.chipMuted}`}>R2</span>
                          </div>
                          <div className={styles.choiceDesc}>{vaultCardBCopy.forwardShortDescription}</div>
                        </div>
                        <ChevronRight size={18} className={styles.choiceChevron} aria-hidden="true" />
                      </button>
                    </div>
                  )}
                </div>
              </section>

              <section className={`${styles.cd} ${styles.firstVisitCard}`}>
                <span className={styles.firstVisitIcon} aria-hidden="true">
                  <Shield size={26} />
                </span>
                <div className={styles.sourceTitle} style={{ marginTop: 16 }}>{vaultCopy.firstVisitTitle}</div>
                <div className={styles.firstVisitDetail}>
                  {vaultCopy.firstVisitDetail}
                </div>
                <button
                  type="button"
                  data-clickable=""
                  data-effect="open"
                  className={styles.btnSecondary}
                  onClick={onUpload}
                >
                  <Upload size={16} aria-hidden="true" />
                  {vaultCopy.uploadDocument}
                </button>
              </section>
            </>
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
              onDownload={actions.onDownload}
              onMove={actions.onMove}
              onDelete={actions.onDelete}
            />
          ) : (
            (data.documents.length > 0 || !data.first_visit) && (
              <DocumentsTable
                documents={viewDocuments}
                filters={filters}
                onFiltersChange={setFilters}
                onView={actions.onViewDocument}
                onDownload={actions.onDownload}
                onMove={actions.onMove}
                onDelete={actions.onDelete}
                renderReportActions={actions.renderReportActions}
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
