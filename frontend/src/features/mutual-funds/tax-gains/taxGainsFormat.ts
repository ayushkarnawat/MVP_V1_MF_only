import { formatRupees } from "../../../lib/format";

export function formatBareRupees(value: string | null | undefined): string {
  const formatted = formatRupees(value);
  return formatted.startsWith("₹") ? formatted.slice(1) : formatted;
}

export function formatRatePercent(rate: string | null | undefined): string {
  if (!rate) return "0";
  const trimmed = rate.trim();
  const [intPart = "0", rawFrac = ""] = trimmed.split(".");
  const padded = rawFrac.padEnd(2, "0");
  const whole = (intPart + padded.slice(0, 2)).replace(/^0+/, "") || "0";
  const rem = padded.slice(2).replace(/0+$/, "");
  return rem ? `${whole}.${rem}` : whole;
}

export function formatUnits(units: string | null | undefined): string {
  if (units == null) return "—";
  const s = units.trim();
  if (!s) return "—";
  const [intPart, fracPart] = s.split(".");
  const formattedInt = intPart.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return fracPart !== undefined ? `${formattedInt}.${fracPart}` : formattedInt;
}

export function formatSignedRupees(value: string | null | undefined): {
  text: string;
  sign: "pos" | "neg" | "zero";
} {
  const base = formatRupees(value);
  if (base === "—" || base === "₹0") {
    return { text: base, sign: "zero" };
  }
  if (base.startsWith("-")) {
    return { text: base, sign: "neg" };
  }
  return { text: `+${base}`, sign: "pos" };
}
