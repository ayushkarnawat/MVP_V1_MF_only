import { Link, useNavigate } from "react-router";
import { paths } from "../../shell/nav/paths";
import { ConsentGate } from "../assets-shared/ConsentGate";
import { goldCopy } from "./goldCopy";
import { GoldDashboardPage } from "./GoldDashboardPage";
import type { GoldDashboardData, GoldDashboardStatus } from "./goldDashboard.types";
import { useGoldDashboard } from "./hooks";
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
  const dashboard = useGoldDashboard();

  const status: GoldDashboardStatus = dashboard.status === "loading" ? "loading"
    : dashboard.status === "error" ? "error"
    : dashboard.status === "empty" ? "empty"
    : dashboard.status === "unavailable" ? "unavailable" : "ready";
  return (
    <>
    <GoldDashboardPage
      data={dashboard.data ? toGoldDashboardData(dashboard.data) : null}
      status={status}
      onAddGold={() => { void navigate(paths.goldAdd()); }}
      onImportStatement={() => { void navigate(paths.import()); }}
      onOpenHolding={id => { void navigate(paths.goldHolding(id)); }}
      onAddCost={() => { /* Add-cost sheet is not wired yet */ }}
      onRetry={() => { dashboard.retry(); }}
    />
    {dashboard.data && <Link to={paths.goldPast()} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.pastHoldings}</Link>}
    </>
  );
}
