import { useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { PageSearch } from "../../../components/search/PageSearch";
import { usePageSearchState } from "../../../components/search/usePageSearchState";
import { Button } from "../../../components/ui/button";
import { usePrintMode } from "../../../lib/printMode";
import { useScope } from "../../../shell/scope/ScopeContext";
import { useMfAnalytics } from "../data/analyticsStore";
import { MutualFundsFrame } from "../frame/MutualFundsFrame";
import { useFundXray } from "../xray/useFundXray";
import * as xrayCopy from "../xray/xrayCopy";
import { defaultSelectedFundId } from "../xray/xrayLogic";
import type { XrayMode } from "../xray/xrayTypes";
import { XrayView } from "../xray/XrayView";
import { AllStocksTable } from "./AllStocksTable";
import { ByFundStrip } from "./ByFundStrip";
import { ByFundTable } from "./ByFundTable";
import styles from "./Holdings.module.css";
import { equityRows } from "./holdingsLogic";
import { viewFromRoute, type HoldingsView } from "./holdingsViewLogic";
import { HoldingsViewSwitch } from "./HoldingsViewSwitch";
import { filterStockRows } from "./stockSearch";
import { TopHoldingsByFund } from "./TopHoldingsByFund";

const NO_CHIPS: Array<"period" | "member" | "category"> = [];

function StocksErrorCard({ onRetry }: { onRetry: () => void }) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center gap-3 rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-8 text-center"
    >
      <h3 className="text-lg font-semibold text-[var(--ui-text)]">
        Couldn't load your holdings data
      </h3>
      <p className="max-w-md text-sm text-[var(--ui-text-muted)]">
        There was a problem reaching our servers. Your data is safe — this is just a connection issue.
      </p>
      <Button
        type="button"
        data-clickable=""
        data-effect="retry"
        onClick={onRetry}
        className="mt-2 rounded-xl px-4 py-2 text-sm font-semibold hover:opacity-95"
      >
        Retry
      </Button>
    </div>
  );
}

function HoldingsBody({
  stocks,
  query,
}: {
  stocks: ReturnType<typeof useMfAnalytics<"stock_holdings">>;
  query: string;
}) {
  if (stocks.status === "error") {
    return <StocksErrorCard onRetry={stocks.retry} />;
  }

  return (
    <div data-testid="holdings-cards" className="flex flex-col gap-[18px]">
      <div data-testid="card-top-holdings">
        <TopHoldingsByFund
          anchor="holdings-top-by-fund"
          state={stocks.status}
          data={stocks.data}
          onRetry={stocks.retry}
        />
      </div>
      <div id="all-holdings" data-testid="card-all-stocks">
        <AllStocksTable
          anchor="holdings-all-stocks"
          state={stocks.status}
          data={stocks.data}
          onRetry={stocks.retry}
          query={query}
        />
      </div>
    </div>
  );
}

function ByFundSkeleton() {
  return (
    <div className={styles.cd} aria-busy="true">
      <div className={styles.sk} style={{ height: 18, width: "30%", marginBottom: 14 }} />
      <div className={styles.sk} style={{ height: 36, width: "100%", marginBottom: 10 }} />
      <div className={styles.sk} style={{ height: 36, width: "100%", marginBottom: 10 }} />
      <div className={styles.sk} style={{ height: 36, width: "100%" }} />
    </div>
  );
}

export default function HoldingsPage() {
  const { text } = usePageSearchState("holdings");
  const { userId } = useScope();
  const printMode = usePrintMode();
  const location = useLocation();
  const navigate = useNavigate();
  const view = viewFromRoute(location.pathname, location.search);

  const stocks = useMfAnalytics("stock_holdings");
  const xray = useFundXray();
  const allRows = useMemo(() => equityRows(stocks.data), [stocks.data]);
  const matchedRows = useMemo(
    () => filterStockRows(allRows, text),
    [allRows, text],
  );

  const [pickedFundId, setPickedFundId] = useState<string | null>(null);
  const [xrayMode, setXrayMode] = useState<XrayMode>("funds");
  const [sectorFocus, setSectorFocus] = useState(false);

  const fundParam = useMemo(() => new URLSearchParams(location.search).get("fund"), [location.search]);
  const selectedFundId = pickedFundId ?? fundParam ?? (xray.data ? defaultSelectedFundId(xray.data) : null);

  function handleViewChange(nextView: HoldingsView) {
    if (nextView === "x-ray") {
      navigate("/portfolio/mutual-funds/holdings/x-ray");
      return;
    }
    if (nextView === "across") {
      navigate("/portfolio/mutual-funds/holdings?view=across");
      return;
    }
    navigate("/portfolio/mutual-funds/holdings");
  }

  const showSearch = printMode || view === "across";

  return (
    <MutualFundsFrame
      tab="holdings"
      utility={
        showSearch ? (
          <PageSearch
            pageKey="holdings"
            noun="stocks"
            chipsAllowed={NO_CHIPS}
            total={allRows.length}
            matched={matchedRows.length}
            userId={userId ?? null}
          />
        ) : undefined
      }
    >
      {printMode ? (
        view === "x-ray" ? (
          <XrayView
            data={xray}
            selectedFundId={selectedFundId}
            mode={xrayMode}
            sectorFocus={sectorFocus}
            onSelectFund={setPickedFundId}
            onModeChange={setXrayMode}
            onSectorFocusChange={setSectorFocus}
          />
        ) : (
          <HoldingsBody stocks={stocks} query={text} />
        )
      ) : (
        <div className={styles.wrap}>
          <div style={{ marginBottom: 16 }}>
            <HoldingsViewSwitch view={view} onViewChange={handleViewChange} />
          </div>
          {view === "by-fund" && (
            <>
              <ByFundStrip data={xray} />
              {xray.status === "loading" ? (
                <ByFundSkeleton />
              ) : xray.status === "error" || !xray.data ? (
                <div
                  role="alert"
                  className="flex flex-col items-center gap-3 rounded-2xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-8 text-center"
                >
                  <h3 className="text-lg font-semibold text-[var(--ui-text)]">{xrayCopy.errorTitle}</h3>
                  <Button
                    type="button"
                    data-clickable=""
                    data-effect="retry"
                    onClick={() => xray.retry()}
                    className="mt-2 rounded-xl px-4 py-2 text-sm font-semibold hover:opacity-95"
                  >
                    {xrayCopy.retry}
                  </Button>
                </div>
              ) : (
                <>
                  <ByFundTable xray={xray.data} />
                  <div className={styles.disc}>{xrayCopy.standardLine}</div>
                </>
              )}
            </>
          )}
          {view === "across" && (
            stocks.status === "error" ? (
              <StocksErrorCard onRetry={stocks.retry} />
            ) : (
              <div id="all-holdings" data-testid="card-all-stocks">
                <AllStocksTable
                  anchor="holdings-all-stocks"
                  state={stocks.status}
                  data={stocks.data}
                  onRetry={stocks.retry}
                  query={text}
                />
              </div>
            )
          )}
          {view === "x-ray" && (
            <XrayView
              data={xray}
              selectedFundId={selectedFundId}
              mode={xrayMode}
              sectorFocus={sectorFocus}
              onSelectFund={setPickedFundId}
              onModeChange={setXrayMode}
              onSectorFocusChange={setSectorFocus}
            />
          )}
        </div>
      )}
    </MutualFundsFrame>
  );
}
