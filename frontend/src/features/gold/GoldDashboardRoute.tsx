import { goldDashboardCopy } from "./goldDashboardCopy";
import { useState } from "react";
import { GoldBenchmarkCard } from "./GoldBenchmarkCard";
import { SameMoneyInGoldCard } from "./SameMoneyInGoldCard";
import { PriceSourceSheet } from "./PriceSourceSheet";
import { Link, useNavigate } from "react-router";
import { paths } from "../../shell/nav/paths";
import { useOptionalImport } from "../../shell/scope/ScopeContext";
import { ConsentGate } from "../assets-shared/ConsentGate";
import { goldCopy } from "./goldCopy";
import { GoldDashboardPage } from "./GoldDashboardPage";
import type { GoldDashboardData, GoldDashboardStatus } from "./goldDashboard.types";
import { useGoldBenchmark, useGoldDashboard } from "./hooks";
import type { GoldDashboard } from "./types";

// The API allows nulls the page's props type does not; fill them with neutral empties (money stays a string).
export function toGoldDashboardData(api: GoldDashboard): GoldDashboardData {
  return {
    ...api,
    excluded_value: api.excluded_value ?? "0",
    holdings: api.holdings.map(holding => ({ ...holding, fine_grams: holding.fine_grams ?? "", as_of: holding.as_of ?? "" })),
  };
}

export default function GoldDashboardRoute() {
  return <ConsentGate><ConsentedDashboard /></ConsentGate>;
}

function ConsentedDashboard() {
  const navigate = useNavigate();
  const imports = useOptionalImport();
  const dashboard = useGoldDashboard();
  const benchmark = useGoldBenchmark();
  const [sourceOpen, setSourceOpen] = useState(false);

  const status: GoldDashboardStatus = dashboard.status === "loading" ? "loading"
    : dashboard.status === "error" ? "error"
    : dashboard.status === "empty" ? "empty"
    : dashboard.status === "unavailable" ? "unavailable" : "ready";
  const data = dashboard.data ? toGoldDashboardData(dashboard.data) : null;
  // Slot stays empty while loading/error or with no holdings (the card itself returns null with no periods).
  const benchmarkSlot = benchmark.status !== "loading" && benchmark.status !== "error" && benchmark.data?.returns && (data?.holdings.length ?? 0) > 0
    ? <GoldBenchmarkCard returns={benchmark.data.returns} />
    : undefined;
  // Backend flags staleness as status "stale" plus price.stale_business_days; passed through unchanged.
  const stale = dashboard.data?.status === "stale"
    ? { businessDays: dashboard.data.price?.stale_business_days, asOf: dashboard.data.price?.as_of ?? dashboard.data.as_of }
    : undefined;
  return (
    <>
    <GoldDashboardPage
      stale={stale}
      benchmarkSlot={benchmarkSlot}
      data={data}
      status={status}
      onAddGold={() => { void navigate(paths.goldAdd()); }}
      onImportStatement={() => { if (imports) imports.openImport(); else void navigate(paths.import()); }}
      onOpenHolding={id => { void navigate(paths.goldHolding(id)); }}
      onAddCost={() => { /* Add-cost sheet is not wired yet */ }}
      onRetry={() => { dashboard.retry(); }}
    />
    {dashboard.data?.price && <>
      <button type="button" onClick={() => setSourceOpen(true)} className="underline decoration-dotted focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.rateSource}</button>
      <PriceSourceSheet quote={dashboard.data.price} open={sourceOpen} onClose={() => setSourceOpen(false)} />
    </>}
    {benchmark.status === "error" && <button type="button" onClick={benchmark.retry} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldDashboardCopy.error.retry}</button>}
    {benchmark.data?.returns && <>
      <SameMoneyInGoldCard
        data={benchmark.data.same_money?.xirr != null ? { ...benchmark.data.same_money, xirr: benchmark.data.same_money.xirr } : null}
        familyXirr={benchmark.data.family_xirr}
        thisMonth={benchmark.data.this_month === null ? null : {
          ...benchmark.data.this_month,
          // The rate direction, history start and one-year figure are produced with same_money, not this_month.
          ...(benchmark.data.same_money?.rate_direction ? { rate_direction: benchmark.data.same_money.rate_direction } : {}),
          ...(benchmark.data.same_money?.history_since ? { history_since: benchmark.data.same_money.history_since } : {}),
          one_year_pct: benchmark.data.same_money?.one_year_pct ?? null,
        }}
      />
    </>}
    {dashboard.data && <Link to={paths.goldPast()} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.pastHoldings}</Link>}
    </>
  );
}
