/**
 * Exact decimal-string arithmetic for money/units/NAV values that arrive
 * from the backend as strings (Python Decimal, JSON-serialized as `str` —
 * see every dashboard response schema). Summing these via `parseFloat`
 * accumulates IEEE-754 float error across additions; this works in integer
 * minor units instead, so the result is exact regardless of how many values
 * are summed. Parsing the *final* result to a number for display formatting
 * (a single, non-accumulating conversion) is fine — this module exists for
 * the accumulation step, not to ban Number() everywhere.
 */

function decimalParts(value: string): { negative: boolean; whole: string; fraction: string } {
  const match = (value || "0").match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return { negative: false, whole: "0", fraction: "" };
  return {
    negative: match[1] === "-",
    whole: match[2],
    fraction: match[3] ?? "",
  };
}

function scaledDecimal(value: string, scale: number): bigint {
  const { negative, whole, fraction } = decimalParts(value);
  const scaled = BigInt(whole + fraction.padEnd(scale, "0"));
  return negative ? -scaled : scaled;
}

function addDecimalStrings(a: string, b: string): string {
  const aParts = decimalParts(a);
  const bParts = decimalParts(b);
  const scale = Math.max(aParts.fraction.length, bParts.fraction.length);

  const sumScaled = scaledDecimal(a, scale) + scaledDecimal(b, scale);
  const negative = sumScaled < 0n;
  const abs = negative ? -sumScaled : sumScaled;
  const divisor = 10n ** BigInt(scale);
  const wholePart = (abs / divisor).toString();
  const fracPart = scale > 0 ? `.${(abs % divisor).toString().padStart(scale, "0")}` : "";
  return `${negative ? "-" : ""}${wholePart}${fracPart}`;
}

export function sumDecimalStrings(values: string[]): string {
  return values.reduce((acc, v) => addDecimalStrings(acc, v || "0"), "0");
}

/** Compares backend Decimal strings without converting through IEEE-754. */
export function compareDecimalStrings(a: string, b: string): -1 | 0 | 1 {
  const scale = Math.max(decimalParts(a).fraction.length, decimalParts(b).fraction.length);
  const left = scaledDecimal(a, scale);
  const right = scaledDecimal(b, scale);
  if (left < right) return -1;
  if (left > right) return 1;
  return 0;
}

function subtractDecimalStrings(a: string, b: string): string {
  const [bWhole, bFrac = ""] = (b || "0").split(".");
  const negatedB = bWhole.startsWith("-")
    ? `${bWhole.slice(1)}${bFrac ? `.${bFrac}` : ""}`
    : `-${bWhole || "0"}${bFrac ? `.${bFrac}` : ""}`;
  return addDecimalStrings(a, negatedB);
}

/** Exact decimal-string subtraction (a - b), for display-only diffs (e.g.
 * TER savings, category outperformance) where the operands are already
 * rounded backend strings — avoids compounding float error before the
 * single, final Number() conversion for formatting. */
export function diffDecimalStrings(a: string, b: string): string {
  return subtractDecimalStrings(a || "0", b || "0");
}

/** Converts a raw decimal-fraction string (e.g. backend XIRR "0.1645", for
 * 16.45%) into an exact percentage display string ("16.45") by shifting the
 * decimal point 2 places right — not by multiplying as a float — so the
 * fraction-to-percent conversion never introduces error before display.
 * Rounds half-up beyond 2 fractional digits (xirr()'s Newton-Raphson output
 * is rarely round) rather than truncating, and normalizes signed zero. */
export function toPercentString(val: string): string {
  const negative = val.startsWith("-");
  const unsigned = negative ? val.slice(1) : val;
  const [whole, frac = ""] = (unsigned || "0").split(".");
  const paddedFrac = frac.padEnd(2, "0");
  const percentWhole = (whole + paddedFrac.slice(0, 2)).replace(/^0+(?=\d)/, "") || "0";
  const percentFracRest = paddedFrac.slice(2); // digits after the shifted decimal point
  const cents = percentFracRest.slice(0, 2).padEnd(2, "0");
  const roundUp = (percentFracRest.charAt(2) || "0") >= "5";

  // A single BigInt on "whole*100 + cents" makes a carry (e.g. 99 cents -> a
  // new whole digit) fall out for free, with no separate carry-propagation logic.
  const combined = BigInt(percentWhole) * 100n + BigInt(cents) + (roundUp ? 1n : 0n);
  if (combined === 0n) return "0.00"; // normalizes "-0.00" from a negative near-zero input
  const combinedStr = combined.toString().padStart(3, "0");
  const roundedWhole = combinedStr.slice(0, -2).replace(/^0+(?=\d)/, "") || "0";
  const roundedCents = combinedStr.slice(-2);
  return `${negative ? "-" : ""}${roundedWhole}.${roundedCents}`;
}

/** Formats a money value (string or number, already-summed/exact) as
 * Indian-locale currency digits with no decimal places, e.g. "1,23,456".
 * Callers prepend the ₹ symbol themselves. */
export function formatIndianCurrency(valStr: string | number): string {
  const num = typeof valStr === "string" ? parseFloat(valStr) : valStr;
  if (isNaN(num)) return "0";
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: 0,
  }).format(num);
}

/** #18: a missing value reads "—", never "₹0". */
export function formatRupeesOrDash(valStr: string | null | undefined): string {
  return valStr === null || valStr === undefined || valStr === "" ? "—" : `₹${formatIndianCurrency(valStr)}`;
}

/** Formats a backend Decimal string with fixed two-place, half-up rounding. */
export function formatDecimal(value: string): string {
  const match = value.trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return "0.00";
  const negative = match[1] === "-";
  const whole = match[2].replace(/^0+(?=\d)/, "") || "0";
  const fraction = (match[3] ?? "").padEnd(3, "0");
  const roundUp = fraction[2] >= "5";
  const scaled = BigInt(whole) * 100n + BigInt(fraction.slice(0, 2)) + (roundUp ? 1n : 0n);
  const digits = scaled.toString().padStart(3, "0");
  const formatted = `${digits.slice(0, -2)}.${digits.slice(-2)}`;
  return negative && scaled !== 0n ? `-${formatted}` : formatted;
}

/** Exact multiplication for decimal-string rates and quantities, without rounding. */
export function multiplyDecimalStrings(a: string, b: string): string {
  const valid = /^[+-]?\d+(?:\.\d*)?$/;
  if (!valid.test(a.trim()) || !valid.test(b.trim())) throw new Error("Invalid decimal");
  const left = decimalParts(a.trim());
  const right = decimalParts(b.trim());
  const scale = left.fraction.length + right.fraction.length;
  const product = BigInt(left.whole + left.fraction) * BigInt(right.whole + right.fraction);
  const digits = product.toString().padStart(scale + 1, "0");
  const fraction = scale ? digits.slice(-scale).replace(/0+$/, "") : "";
  const whole = scale ? digits.slice(0, -scale) : digits;
  return (product !== 0n && left.negative !== right.negative ? "-" : "") + whole + (fraction ? "." + fraction : "");
}

/** Rounds a non-negative or signed decimal string half-up (away from zero) to
 * 2 places, exactly (BigInt), so it fits the API's 2-decimal Money fields. */
export function roundToPaise(value: string): string {
  const match = value.trim().match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) throw new Error("Invalid decimal");
  const fraction = (match[3] ?? "").padEnd(3, "0");
  const scaled = BigInt(match[2]) * 100n + BigInt(fraction.slice(0, 2)) + (fraction[2] >= "5" ? 1n : 0n);
  const digits = scaled.toString().padStart(3, "0");
  return `${match[1] === "-" && scaled !== 0n ? "-" : ""}${digits.slice(0, -2)}.${digits.slice(-2)}`;
}
