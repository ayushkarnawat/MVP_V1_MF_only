import { Link, useNavigate } from "react-router";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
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
  const navigate = useNavigate();
  const consent = useAssetConsent();
  const dashboard = useGoldDashboard();

  if (consent.status === "ready" && consent.data && !consent.data.accepted) {
    return (
      <AssetConsentScreen
        notice={consent.data}
        onAgree={() => { void postAssetConsent().then(() => { consent.retry(); dashboard.retry(); }); }}
        onCancel={() => { void navigate(paths.portfolio()); }}
      />
    );
  }

  const status: GoldDashboardStatus = consent.status === "loading" ? "loading"
    : consent.status === "error" ? "error"
    : dashboard.status === "loading" ? "loading"
    : dashboard.status === "error" ? "error"
    : dashboard.status === "empty" ? "empty"
    : dashboard.status === "unavailable" ? "unavailable" : "ready";
  return (
    <>
    <GoldDashboardPage
      data={dashboard.data ? toGoldDashboardData(dashboard.data) : null}
      status={status}
      onAddGold={() => { /* Add gold flow is not wired yet (needs member list and save mapping) */ }}
      onImportStatement={() => { void navigate(paths.import()); }}
      onOpenHolding={id => { void navigate(paths.goldHolding(id)); }}
      onAddCost={() => { /* Add-cost sheet is not wired yet */ }}
      onRetry={() => { consent.retry(); dashboard.retry(); }}
    />
    {consent.status === "ready" && consent.data?.accepted && dashboard.data && <Link to={paths.goldPast()} className="underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--ui-focus)]">{goldCopy.pastHoldings}</Link>}
    </>
  );
}
