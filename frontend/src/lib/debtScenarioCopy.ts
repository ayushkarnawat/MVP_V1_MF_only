import type { DebtScenarioType, RateChangePP } from "./debtScenarioTypes";

export const DEBT_SCENARIO_COPY = {
  rateTitle: "If interest rates rise",
  rateExplanation: "Estimate per fund: modified duration × rate change. Ignores convexity and credit moves.",
  headers: ["Fund", "Debt type", "Mod. duration", "Your value", "Estimated move", "In rupees"],
  total: "Your debt, total",
  creditTitle: "If credit spreads widen",
  noDuration: "assumption, no duration",
  ownNav: "This fund's own NAV",
  spread: "spread",
} as const;

export const DEBT_RATE_PRESETS: readonly { value: RateChangePP; label: string }[] = [
  { value: "0.5", label: "+0.5%" },
  { value: "1", label: "+1%" },
  { value: "2", label: "+2%" },
  { value: "-1", label: "−1%" },
];

export const DEBT_SCENARIO_TYPE_LABELS: Record<DebtScenarioType, string> = {
  overnight_liquid: "Overnight & liquid",
  money_market: "Money market",
  short_term: "Short term",
  medium_long: "Medium & long",
  government: "Government",
  credit_risk: "Credit risk",
  target_maturity: "Target maturity",
  fixed_maturity: "Fixed maturity",
  hybrid: "Hybrid",
};

// The plan's sign-off note must not ship; replacement wording awaits the owner.
export const CREDIT_SPREAD_NOTE: string | null = null;
