import { compareDecimalStrings } from "../../lib/decimal";
import type { AllocationResponse, ClassRowOut } from "./types";

// Module fields are omitted entirely on responses without module assets.
export type AllocationPayload = AllocationResponse & {
  by_source?: Record<string, Record<string, string>>;
  tracked_wealth?: string | null;
  footnotes?: string[];
  rough_entry_count?: number;
  performance_value?: string | null;
  performance_excluded_value?: string;
  // Net (after loans) property class total; classes[].value stays gross. Absent without module assets.
  real_estate_net?: string;
};

// Display-only ratio, keeping backend decimal strings exact until rounding for the screen.
export function trackedShare(value: string | null, total: string | null | undefined): string | null {
  if (value == null || total == null || compareDecimalStrings(total, "0") <= 0) return null;
  const [whole, fraction = ""] = value.split(".");
  const [totalWhole, totalFraction = ""] = total.split(".");
  const scale = Math.max(fraction.length, totalFraction.length);
  const numerator = BigInt(whole + fraction.padEnd(scale, "0")) * 1000n;
  const denominator = BigInt(totalWhole + totalFraction.padEnd(scale, "0"));
  const absolute = numerator < 0n ? -numerator : numerator;
  const rounded = absolute / denominator + (absolute % denominator * 2n >= denominator ? 1n : 0n);
  return (numerator < 0n && rounded !== 0n ? "-" : "") + (rounded / 10n).toString()
    + "." + (rounded % 10n).toString();
}

export function netPropertyRow(data: AllocationPayload): ClassRowOut | null {
  const row = data.classes.find(candidate => candidate.key === "real_estate" && candidate.status === "live");
  const sources = Object.values(data.by_source?.real_estate ?? {});
  const nonzero = sources.filter(value => compareDecimalStrings(value, "0") !== 0);
  // classes[].value and percentage are gross; real_estate_net (or the net per-source values) is the net total.
  // Never add money on the client when only per-source values exist and several contribute.
  // Prefer the API's net class total; the per-source fallback serves payloads that predate it.
  const value = data.real_estate_net ?? (nonzero.length === 1 ? nonzero[0] : nonzero.length === 0 ? sources[0] : undefined);
  if (!row || value === undefined) return null;
  return { ...row, value, percentage: trackedShare(value, data.tracked_wealth) };
}
