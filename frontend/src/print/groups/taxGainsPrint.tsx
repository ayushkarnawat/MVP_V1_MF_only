import { useCallback, type ReactNode } from "react";
import { EstimateCard } from "../../features/mutual-funds/tax-gains/EstimateCard";
import { NotIncludedCard } from "../../features/mutual-funds/tax-gains/NotIncludedCard";
import { GainsByFundHouse } from "../../features/mutual-funds/tax-gains/GainsByFundHouse";
import { TaxTiles } from "../../features/mutual-funds/tax-gains/TaxTiles";
import { getTaxGains } from "../../features/mutual-funds/tax-gains/taxGainsApi";
import { TAX_GAINS_COPY } from "../../features/mutual-funds/tax-gains/taxGainsCopy";
import { useMfSection } from "../../features/mutual-funds/data/useMfDashboard";
import { useScope } from "../../shell/scope/ScopeContext";
import { usePrintSettled } from "../usePrintSettled";

export function TaxGainsSectionPrint() {
  const { viewMode, memberId } = useScope();
  const scope = viewMode === "aggregate" ? "family" : (memberId ?? "family");
  const load = useMfSection(useCallback(() => getTaxGains(scope), [scope]), [scope]);
  const settled = load.status !== "loading";
  usePrintSettled("tax-and-gains-summary", settled);

  if (!settled) return null;

  if (load.status === "error" || !load.data) {
    return (
      <section>
        <h3>{TAX_GAINS_COPY.error}</h3>
        <p>This section failed to load, but the rest of the page is unaffected.</p>
      </section>
    );
  }

  const data = load.data;
  return (
    <div data-tax-gains-print="">
      <style>{`
        [data-tax-gains-print] :is(h3,h4) { break-after: avoid; }
        [data-tax-gains-print] :is(tr,li) { break-inside: avoid; }
      `}</style>
      <TaxTiles data={data} />
      {data.has_sales ? (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1.2fr 1fr",
            gap: 16,
            marginTop: 16,
            alignItems: "start",
          }}
        >
          <GainsByFundHouse rows={data.by_amc} />
          <EstimateCard data={data} />
        </div>
      ) : (
        <p style={{ marginTop: 12, fontSize: 13, color: "var(--ui-text-muted)" }}>
          {TAX_GAINS_COPY.noSalesTitle}
        </p>
      )}
      <NotIncludedCard data={data} />
    </div>
  );
}

export const taxGainsPrintSections: Record<string, () => ReactNode> = {
  "tax-and-gains-summary": () => <TaxGainsSectionPrint />,
};
