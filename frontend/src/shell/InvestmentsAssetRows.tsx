import { assetsSharedCopy } from "../features/assets-shared/assetsSharedCopy";
import { netPropertyRow, trackedShare } from "../features/home/allocationMapping";
import type { AllocationPayload } from "../features/home/allocationMapping";
import { compareDecimalStrings } from "../lib/decimal";
import { InvestmentsClassRows, type InvestmentsClassRow } from "./InvestmentsClassRows";
import { useRegistry } from "./registry/RegistryContext";

export function InvestmentsAssetRows({ data }: { data: AllocationPayload | null }) {
  const routes = useRegistry();
  const rows: InvestmentsClassRow[] = [];
  const disabled = routes.filter(route => (route.id === "portfolio-gold" || route.id === "portfolio-real-estate")
    && route.status === "placeholder");
  for (const gross of data?.classes ?? []) {
    if (gross.key !== "gold" && gross.key !== "real_estate") continue;
    const routeId = gross.key === "gold" ? "portfolio-gold" : "portfolio-real-estate";
    const row = gross.key === "real_estate" && data ? netPropertyRow(data) : gross;
    if (routes.find(route => route.id === routeId)?.status !== "live" || !row || row.status !== "live"
      || row.value === null || row.percentage === null) continue;
    if (gross.key === "real_estate" && compareDecimalStrings(row.value, "0") === 0) continue;
    // Allocation has no class cost or gain. Empty strings format as unavailable, never zero.
    rows.push({ key: gross.key, value: row.value,
      share: trackedShare(row.value, data?.tracked_wealth) ?? row.percentage,
      invested: "", gain: "", xirr: null });
  }
  if (!rows.length && !disabled.length) return null;
  return <div className="overflow-x-auto"><table className="w-full"><tbody>
    <InvestmentsClassRows rows={rows} />
    {disabled.map(route => <tr key={route.id} className="border-b border-[var(--ui-divider)] text-[13px] text-[var(--ui-text-muted)]">
      <td className="px-2.5 py-[var(--space-3)]">{route.label}</td>
      <td colSpan={5} className="px-2.5 py-[var(--space-3)] text-right">{assetsSharedCopy.soon}</td>
    </tr>)}
  </tbody></table></div>;
}
