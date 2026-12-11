import { useNavigate } from "react-router";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "../assets-shared/api";
import { AssetConsentScreen } from "../assets-shared/AssetConsentScreen";
import { useAssetConsent } from "../assets-shared/hooks";
import { RealEstateDashboardPage } from "./RealEstateDashboardPage";
import type { DashboardData } from "./RealEstateDashboardPage.props";
import { useRealEstateDashboard } from "./hooks";
import type { RealEstateDashboard } from "./types";

// The API allows nulls the page's props type does not; fill them with neutral empties (money stays a string).
export function toRealEstateDashboardData(api: RealEstateDashboard): DashboardData {
  return {
    ...api,
    tiles: { ...api.tiles },
    properties: api.properties.map(property => ({
      ...property,
      group: property.group ?? "",
      type: property.type ?? "",
      occupancy: property.occupancy ?? "",
      current_value: property.current_value,
      source_label: property.source_label ?? "",
      as_of: property.as_of ?? "",
    })),
  };
}

export default function RealEstateDashboardRoute() {
  const navigate = useNavigate();
  const consent = useAssetConsent();
  const dashboard = useRealEstateDashboard();

  if (consent.status === "ready" && consent.data && !consent.data.accepted) {
    return (
      <AssetConsentScreen
        notice={consent.data}
        onAgree={() => { void postAssetConsent().then(() => { consent.retry(); dashboard.retry(); }); }}
        onCancel={() => { void navigate(paths.portfolio()); }}
      />
    );
  }

  const status = consent.status === "loading" || dashboard.status === "loading" ? "loading"
    : consent.status === "error" || dashboard.status === "error" ? "error" : undefined;
  return (
    <RealEstateDashboardPage
      data={dashboard.data ? toRealEstateDashboardData(dashboard.data) : null}
      // The API has growth per property only; no family-level series, so the page shows its own "unavailable" note.
      growth={null}
      status={status}
      onRetry={() => { consent.retry(); dashboard.retry(); }}
<<<<<<< HEAD
      onAddProperty={() => { /* Add property flow is not wired yet (needs member, PIN lookup, save mapping) */ }}
      onOpenProperty={id => { void navigate(paths.property(id)); }}
=======
      onAddProperty={() => { void navigate(paths.realEstateAdd()); }}
      onOpenProperty={() => { /* No property detail route yet */ }}
>>>>>>> batch/gre-h-w2d
    />
  );
}
