import { vaultCopy } from "./vaultCopy";
import type { VaultDocument, VaultFilters, VaultKind, VaultView } from "./vaultTypes";

export function formatTemplate(template: string, vars: Record<string, string | number>): string {
  let out = template;
  for (const [key, value] of Object.entries(vars)) {
    out = out.replaceAll(`{${key}}`, String(value));
  }
  return out;
}

const AVATAR_COLORS = [
  "var(--c3)",
  "var(--c7)",
  "var(--c5)",
  "var(--c2)",
  "var(--c4)",
  "var(--c6)",
  "var(--c1)",
] as const;

export function capitalizeName(name: string): string {
  return name
    .trim()
    .replace(/\b\w/g, char => char.toUpperCase());
}

export function memberInitial(name: string): string {
  const trimmed = name.trim();
  return trimmed ? trimmed.charAt(0).toUpperCase() : "?";
}

export function memberAvatarColor(key: string): string {
  let hash = 0;
  for (let i = 0; i < key.length; i += 1) {
    hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
  }
  return AVATAR_COLORS[hash % AVATAR_COLORS.length];
}

export function kindLabel(kind: VaultKind): string {
  switch (kind) {
    case "soa":
      return vaultCopy.kinds.soa;
    case "gains":
      return vaultCopy.kinds.gains;
    case "confirmation":
      return vaultCopy.kinds.confirmation;
    case "form":
      return vaultCopy.kinds.form;
    case "report":
      return vaultCopy.kinds.report;
    case "kyc_ack":
      return "KYC ack";
    case "nomination_ack":
      return "Nomination ack";
    case "other":
      return "Other";
  }
}

export function filterDocuments(
  documents: VaultDocument[],
  filters: VaultFilters,
  view: VaultView = "all",
): VaultDocument[] {
  const query = filters.q.trim().toLowerCase();
  return documents.filter(doc => {
    if (view === "uploaded" && doc.how_it_came !== "Upload") return false;
    if (view === "created" && doc.how_it_came !== "Created" && doc.kind !== "report") return false;
    if (filters.member !== "all") {
      if (filters.member === "family") {
        if (doc.member_id !== null) return false;
      } else if (doc.member_id !== filters.member) {
        return false;
      }
    }
    if (filters.type !== "all" && doc.kind !== filters.type) return false;
    if (filters.fund !== "all" && !doc.title.includes(filters.fund)) return false;
    if (
      filters.year !== "all" &&
      !doc.added_on.includes(filters.year) &&
      !doc.period_label.includes(filters.year)
    ) {
      return false;
    }
    if (query) {
      const hay = [
        doc.title,
        doc.member_label,
        doc.issuer,
        doc.period_label,
        doc.folio_masked ?? "",
        doc.how_it_came,
        kindLabel(doc.kind),
      ]
        .join(" ")
        .toLowerCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  });
}

/** Formats (bytes / limitBytes) * 100 to at most one decimal place without floating-point formatting helpers. */
export function bucketWidthPct(bytes: number, limitBytes: number): string {
  if (limitBytes <= 0 || bytes <= 0) return "0%";
  const tenths = Math.round((bytes * 1000) / limitBytes);
  const whole = Math.floor(tenths / 10);
  const frac = tenths % 10;
  return frac === 0 ? `${whole}%` : `${whole}.${frac}%`;
}
