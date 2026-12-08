export function formatCategoryAum(value: string | null): string {
  if (value == null) return "—";
  const trimmed = value.trim();
  const match = trimmed.match(/^([+-]?)(\d+)(?:\.(\d*))?$/);
  if (!match) return "—";

  const isNegative = match[1] === "-";
  const intPart = match[2];
  const fracPart = match[3] ?? "";

  // Input is in rupees lakh; L Cr = value / 1e7, so tenths of L Cr = value / 1e6.
  const shiftedInt = intPart.length > 6 ? intPart.slice(0, intPart.length - 6) : "0";
  const remInt = intPart.length >= 6 ? intPart.slice(intPart.length - 6) : intPart.padStart(6, "0");
  const remainderDigits = remInt + fracPart;

  let tenths = BigInt(shiftedInt);
  if (remainderDigits.length > 0 && remainderDigits[0] >= "5") {
    tenths += 1n;
  }

  const whole = tenths / 10n;
  const dec = tenths % 10n;
  const prefix = isNegative && tenths > 0n ? "-₹" : "₹";
  return `${prefix}${whole}.${dec} L Cr`;
}
