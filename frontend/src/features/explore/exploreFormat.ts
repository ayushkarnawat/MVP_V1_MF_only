import { formatRupees } from "@/lib/format";

export { formatDate, formatRupees } from "@/lib/format";
export { formatSignedPercent } from "@/features/individual-fund/fundFormat";

/** Whole crore with Indian grouping (fund size is stored in crore). Reuses the
 * BigInt-based rupee formatter so a decimal string is never parsed as a float. */
export function formatCrore(value: string | null | undefined): string {
  return formatRupees(value).replace("₹", "");
}
