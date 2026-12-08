import { formatCompactRupees, formatRupees } from "@/lib/format";

export { formatDate, formatRupees } from "@/lib/format";
export { formatSignedPercent } from "@/features/individual-fund/fundFormat";

export const DASH = "—";

function parseDecimalString(value: string | null | undefined): { negative: boolean; whole: string; fraction: string } | null {
  if (value == null) return null;
  const match = String(value).trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return null;
  return { negative: match[1] === "-", whole: match[2], fraction: match[3] ?? "" };
}

/** Fixed `digits` places, half-up on the first dropped digit (like formatPercent),
 * done in BigInt so a decimal string is never parsed as a float. A value that
 * rounds to zero loses its sign. */
function roundFixed(value: string | null | undefined, digits: number): { sign: -1 | 0 | 1; text: string } | null {
  const parsed = parseDecimalString(value);
  if (!parsed) return null;
  const kept = parsed.fraction.slice(0, digits).padEnd(digits, "0");
  let scaled = BigInt(parsed.whole + kept);
  if ((parsed.fraction[digits] ?? "0") >= "5") scaled += 1n;
  if (scaled === 0n) {
    return { sign: 0, text: digits > 0 ? `0.${"0".repeat(digits)}` : "0" };
  }
  const divisor = 10n ** BigInt(digits);
  const text = digits > 0 ? `${scaled / divisor}.${(scaled % divisor).toString().padStart(digits, "0")}` : scaled.toString();
  return { sign: parsed.negative ? -1 : 1, text };
}

/** Whole crore with Indian grouping (fund size is stored in crore). Reuses the
 * BigInt-based rupee formatter so a decimal string is never parsed as a float. */
export function formatCrore(value: string | null | undefined): string {
  return formatRupees(value).replace("₹", "");
}

/** A plain ratio (e.g. Sharpe): "1.1200" gives "1.12". */
export function formatRatio(value: string | null | undefined, digits = 2): string {
  const r = roundFixed(value, digits);
  if (!r) return DASH;
  return r.sign < 0 ? `-${r.text}` : r.text;
}

/** Percent points without "%": "0.5200" gives "+0.52"; zero carries no sign. */
export function formatPoints(
  value: string | null | undefined,
  { digits = 2, signed = true }: { digits?: number; signed?: boolean } = {},
): string {
  const r = roundFixed(value, digits);
  if (!r) return DASH;
  if (r.sign < 0) return `-${r.text}`;
  return signed && r.sign > 0 ? `+${r.text}` : r.text;
}

/** Rupees to whole crore (1 Cr = 10^7 rupees), Indian grouping, no symbol. The
 * division is a decimal-point shift on the string, then formatCrore's half-up. */
export function formatCroreFromRupees(
  value: string | null | undefined,
  { signed = false }: { signed?: boolean } = {},
): string {
  const parsed = parseDecimalString(value);
  if (!parsed) return DASH;
  const whole = parsed.whole.padStart(8, "0");
  const shifted = `${parsed.negative ? "-" : ""}${whole.slice(0, -7)}.${whole.slice(-7)}${parsed.fraction}`;
  const out = formatCrore(shifted);
  return signed && !parsed.negative && out !== "0" ? `+${out}` : out;
}

/** formatCompactRupees without the "₹": "12100000" gives "1.21 Cr", "4010" gives "4,010". */
export function formatCompactCount(value: string | null | undefined): string {
  return formatCompactRupees(value).replace("₹", "");
}

/** Rupees lakh to crore (1 Cr = 100 lakh) as a decimal-point shift on the string,
 * never a float. Fund sizes (scheme_aaum.aaum_value) arrive in lakh. */
export function lakhToCrore(value: string | null | undefined): string | null {
  if (value == null) return null;
  const trimmed = value.trim();
  if (!/^-?\d+(?:\.\d+)?$/.test(trimmed)) return null;
  const isNegative = trimmed.startsWith("-");
  const unsigned = isNegative ? trimmed.slice(1) : trimmed;
  const [whole, fraction = ""] = unsigned.split(".");
  const digits = whole.padStart(3, "0");
  const shifted = `${digits.slice(0, -2)}.${digits.slice(-2)}${fraction}`;
  return isNegative ? `-${shifted}` : shifted;
}
