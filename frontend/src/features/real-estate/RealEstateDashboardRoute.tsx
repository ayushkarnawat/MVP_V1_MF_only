import { useNavigate } from "react-router";
import { paths } from "../../shell/nav/paths";
import { ConsentGate } from "../assets-shared/ConsentGate";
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
  return <ConsentGate><ConsentedDashboard /></ConsentGate>;
}

function ConsentedDashboard() {
  const navigate = useNavigate();
  const dashboard = useRealEstateDashboard();

  const status = dashboard.status === "loading" ? "loading"
    : dashboard.status === "error" ? "error" : undefined;
  return (
    <RealEstateDashboardPage
      data={dashboard.data ? toRealEstateDashboardData(dashboard.data) : null}
      // The API has growth per property only; no family-level series, so the page shows its own "unavailable" note.
      growth={null}
      status={status}
      onRetry={() => { dashboard.retry(); }}
      onAddProperty={() => { void navigate(paths.realEstateAdd()); }}
      onOpenProperty={id => { void navigate(paths.property(id)); }}
    />
  );
}
