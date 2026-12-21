import { useContext, useEffect, useState } from "react";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import { CreateTaxReportDialog } from "../../../components/reports/CreateTaxReportDialog";
import { ReportJobFlow } from "../../../components/reports/ReportJobFlow";
import type { ReportJob } from "../../../lib/reports/reportsTypes";
import { EstimateCard } from "./EstimateCard";
import { GainsByFundHouse } from "./GainsByFundHouse";
import { LotsTable } from "./LotsTable";
import { NoSalesCard } from "./NoSalesCard";
import { NotIncludedCard } from "./NotIncludedCard";
import { TaxBanners } from "./TaxBanners";
import { TaxTiles } from "./TaxTiles";
import { TaxYearBar } from "./TaxYearBar";
import { getTaxGains } from "./taxGainsApi";
import { TAX_GAINS_COPY } from "./taxGainsCopy";
import type { TaxGainsPageProps } from "./taxGainsTypes";
import styles from "./taxGains.module.css";

export function TaxGainsPage({
  data,
  scope,
  mfcentral,
  showCreateReportHint,
  status,
  onRetry,
  onCreateReport,
}: TaxGainsPageProps) {
  const [activeData, setActiveData] = useState(data);
  const [lotView, setLotView] = useState<"realised" | "unrealised">("realised");
  const [reportOpen, setReportOpen] = useState(false);
  const [reportJob, setReportJob] = useState<ReportJob | null>(null);
  const shellScope = useContext(ScopeContext);
  const members = shellScope?.members ?? activeData.parts.map(part => ({ id: part.member_id, name: part.name }));

  useEffect(() => {
    setActiveData(data);
  }, [data]);

  const handleYearChange = async (year: string) => {
    const next = await getTaxGains(scope, year);
    setActiveData(next);
  };

  const handleCreateReport = () => {
    if (onCreateReport) {
      onCreateReport();
      return;
    }
    setReportOpen(true);
  };

  if (status === "loading") {
    return (
      <div data-testid="mf-tg-page" role="status" className={styles.statusBox}>
        {TAX_GAINS_COPY.loading}
      </div>
    );
  }

  if (status === "error") {
    return (
      <div data-testid="mf-tg-page" role="alert" className={styles.statusBox}>
        <span>{TAX_GAINS_COPY.error}</span>
        <button
          type="button"
          data-clickable=""
          data-effect="retry"
          className={`${styles.btnOutline} ${styles.btnOutlineSmall}`}
          onClick={onRetry}
        >
          {TAX_GAINS_COPY.retry}
        </button>
      </div>
    );
  }

  return (
    <div data-testid="mf-tg-page" className={styles.page}>
      <TaxBanners
        data={activeData}
        scope={scope}
        mfcentral={mfcentral}
        showCreateReportHint={showCreateReportHint}
        status={status}
      />

      <TaxYearBar
        data={activeData}
        onYearChange={handleYearChange}
        onCreateReport={handleCreateReport}
      />

      <TaxTiles data={activeData} />

      {activeData.has_sales ? (
        <>
          <div className={styles.splitGrid}>
            <GainsByFundHouse rows={activeData.by_amc} />
            <EstimateCard data={activeData} />
          </div>
          <LotsTable
            parts={activeData.parts}
            view={lotView}
            onViewChange={setLotView}
          />
        </>
      ) : (
        <NoSalesCard
          taxYear={activeData.tax_year}
          availableYears={activeData.available_years}
          onYearChange={handleYearChange}
        />
      )}

      <NotIncludedCard data={activeData} />

      <div className={styles.disc}>{TAX_GAINS_COPY.standardLine}</div>

      {reportOpen && <CreateTaxReportDialog open members={members} availableYears={activeData.available_years}
        taxYear={activeData.tax_year} scope={scope} ruleVersion={activeData.rule_version}
        rulesCaReviewed={activeData.rules_ca_reviewed !== false}
        onClose={() => setReportOpen(false)} onCreated={job => { setReportOpen(false); setReportJob(job); }} />}
      {reportJob && <ReportJobFlow job={reportJob} taxYear={activeData.tax_year} ruleVersion={activeData.rule_version}
        onClose={() => setReportJob(null)} onChoose={() => setReportOpen(true)} />}
    </div>
  );
}
