import { ShareOfWealthTiles } from "./components/ShareOfWealthTiles";
import type { AllocationGre } from "./components/ShareOfWealthTiles.props";
import type { AllocationResponse } from "./types";

type AllocationPayload = AllocationResponse & Partial<Omit<AllocationGre, keyof AllocationResponse | "tracked_wealth">> & { tracked_wealth?: string | null };

export function ShareOfWealth({ data }: { data: AllocationPayload | null }) {
  if (!data || typeof data.tracked_wealth !== "string" || !data.by_source || !data.footnotes
    || data.rough_entry_count === undefined || typeof data.performance_value !== "string"
    || typeof data.performance_excluded_value !== "string") return null;
  return <ShareOfWealthTiles data={{ ...data, tracked_wealth: data.tracked_wealth,
    by_source: data.by_source, footnotes: data.footnotes, rough_entry_count: data.rough_entry_count,
    performance_value: data.performance_value, performance_excluded_value: data.performance_excluded_value }} />;
}
