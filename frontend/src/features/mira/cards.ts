export const MIRA_CARDS = [
  "home-wealth",
  "home-allocation",
  "mf-overview-glance",
] as const;

export type MiraCardName = (typeof MIRA_CARDS)[number];
