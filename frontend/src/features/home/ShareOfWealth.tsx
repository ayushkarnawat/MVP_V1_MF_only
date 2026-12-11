import { netPropertyRow, trackedShare } from "./allocationMapping";
import type { AllocationPayload } from "./allocationMapping";
import { ShareOfWealthTiles } from "./components/ShareOfWealthTiles";

export function ShareOfWealth({ data }: { data: AllocationPayload | null }) {
  if (!data || typeof data.tracked_wealth !== "string") return null;
  const property = netPropertyRow(data);
  const classes = data.classes.flatMap(row => row.key === "real_estate"
    ? property ? [property] : []
    : [{ ...row, percentage: trackedShare(row.value, data.tracked_wealth) }]);
  return <ShareOfWealthTiles data={{ ...data, classes, tracked_wealth: data.tracked_wealth,
    by_source: data.by_source ?? {}, footnotes: data.footnotes ?? [], rough_entry_count: data.rough_entry_count ?? 0,
    performance_value: data.performance_value ?? "", performance_excluded_value: data.performance_excluded_value ?? "" }} />;
}
