import { useEffect, useState } from "react";
import { EstimateCard } from "./EstimateCard";
import { GainsByFundHouse } from "./GainsByFundHouse";
import { LotsTable } from "./LotsTable";
import { NoSalesCard } from "./NoSalesCard";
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

      <div className={styles.disc}>{TAX_GAINS_COPY.standardLine}</div>

      {reportOpen && (
        <div className={styles.dialogBackdrop}>
          <div
            role="dialog"
            aria-modal="true"
            aria-label={TAX_GAINS_COPY.createReport}
            data-testid="mf-rp-dialog"
            className={styles.dialog}
          >
            <h2 className={styles.h3}>{TAX_GAINS_COPY.createReport}</h2>
            <button
              type="button"
              data-clickable=""
              data-effect="open"
              className={styles.btnOutline}
              onClick={() => setReportOpen(false)}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
