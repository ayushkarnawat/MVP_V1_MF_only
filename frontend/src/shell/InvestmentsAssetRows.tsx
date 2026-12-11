import type { AllocationResponse } from "../features/home/types";
import { InvestmentsClassRows, type InvestmentsClassRow } from "./InvestmentsClassRows";
import { useRegistry } from "./registry/RegistryContext";

export function InvestmentsAssetRows({ data }: { data: AllocationResponse | null }) {
  const routes = useRegistry();
  const rows: InvestmentsClassRow[] = [];
  for (const row of data?.classes ?? []) {
    // Home allocation exposes gross property value; the net-worth route is not implemented.
    if (row.key !== "gold") continue;
    const routeId = "portfolio-gold";
    if (routes.find(route => route.id === routeId)?.status !== "live" || row.status !== "live"
      || row.value === null || row.percentage === null) continue;
    // Allocation has no class cost or gain. Empty strings format as unavailable, never zero.
    rows.push({ key: row.key, value: row.value, share: row.percentage, invested: "", gain: "", xirr: null });
  }
  if (!rows.length) return null;
  return <div className="overflow-x-auto"><table className="w-full"><tbody><InvestmentsClassRows rows={rows} /></tbody></table></div>;
}
