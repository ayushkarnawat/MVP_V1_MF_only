export const MIRA_CARDS = [
  "home-wealth",
  "home-allocation",
  "mf-overview-glance",
  "mf-tax-working",
  "mf-tax-tab",
  "explore-compare-overlap",
  "vault-row",
  "profile-folio-health",
  "fund-returns",
  "gold-add",
  "property-add",
  "contacts-add",
] as const;

export type MiraCardName = (typeof MIRA_CARDS)[number];
