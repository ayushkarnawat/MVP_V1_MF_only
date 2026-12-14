import { formatDataDateTail } from "@/lib/dataDates";
import type {
  PerformancePeriod,
  PeriodReturnsResponse,
  RollingWindow,
  ScoreResponse,
  Tone,
} from "./types";

export const COMING_SOON = "Coming soon";

export const DEBT_RISK_COPY = {
  title: "Risk metrics",
  mediumLongBands: "3Y \u00b7 bands vs Medium & long funds",
  liquidBands: "3Y \u00b7 bands vs Overnight & liquid funds",
  volatility: "Volatility",
  maxDrawdown: "Max drawdown",
  sharpe: "Sharpe ratio",
  modifiedDuration: "Mod. duration",
  low: "Low",
  typical: "Typical",
  hiddenSharpe: "Not meaningful for a liquid fund",
  typicalDuration: "Typical for Medium & long",
} as const;

export const DEBT_PEER_COPY = {
  notAnIndex: "not an index",
  smallGroup: "Small peer group",
  fundRow: "This fund",
  peerRow: "Peer median",
  printedColumns: ["1Y", "3Y", "5Y"],
} as const;

export function riskFreeRateLine(label: string): string {
  return `Risk-free rate: ${label}`;
}

export function debtBenchmarkNote(benchmark: string): string {
  return `The fund's official benchmark (${benchmark}) is not available to us as a daily series. Its returns as printed by the fund house are below.`;
}

export function debtPrintedAsOf(dateLabel: string): string {
  return `as printed, ${dateLabel}`;
}

export const DEBT_DETAIL_LABELS = {
  score: "Unifolio score",
  debtType: "Debt type",
  category: "Category",
  unknown: "Unknown",
  unratedBonds: "Unrated bonds",
  class: "Class",
  years: "yrs",
  missing: "—",
  unrated: "NR",
  sovereign: "SOV",
  aa: "AA",
};
export const DEBT_PRC_RISK_WORDS = ["relatively low", "moderate", "relatively high"] as const;
export const DEBT_RISKOMETER_WORDS = [
  "Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High",
] as const;
export const DEBT_INSTRUMENT_KIND_LABELS: Record<string, string> = {
  gsec: "G-Sec", bond: "Bond", ncd: "NCD", tbill: "T-bill", cd: "CD", cp: "CP",
};
export const DEBT_CARD_TITLES = {
  profile: "Debt profile",
  credit: "Credit quality",
  maturity: "Maturity ladder",
  holdings: "Top holdings",
};
export const DEBT_LADDER_SUBTITLE = "When the fund's bonds pay back";
export const DEBT_CREDIT_SUBTITLE = "Share of the fund";
export const DEBT_PROFILE_LABELS = {
  ytm: "Portfolio YTM",
  modified_duration: "Mod. duration",
  macaulay_duration: "Macaulay duration",
  average_maturity: "Avg maturity",
  prc: "Risk class (PRC)",
  riskometer: "Riskometer",
};
export function debtPrcSentence(cell: string, rateRisk: string, creditRisk: string): string {
  return `PRC ${cell}: ${rateRisk} interest-rate risk, ${creditRisk} credit risk allowed by the scheme rules (the limit, not what it holds now).`;
}
export const DEBT_NOT_SCORED_TITLE = "Not scored yet.";
export const DEBT_NOT_SCORED_REASON =
  "Our score covers diversified equity funds for now; parts like P/E and benchmark capture do not apply to bonds. A debt score is planned.";
export const DEBT_ALLOCATION_TABS = [
  { value: "allocation_rating", label: "Rating" },
  { value: "allocation_instrument", label: "Instrument" },
  { value: "allocation_maturity", label: "Maturity" },
] as const;
export const DEBT_HOLDING_HEADERS = ["Instrument", "Rating", "Type", "Yield", "Matures", "% of fund"] as const;
export function debtHoldingsCountText(count: number): string {
  return `All ${count} holdings`;
}
export const DEBT_BASIS_LABELS = {
  file_footer: "From the fund house's portfolio file",
  computed: "Computed",
  factsheet: "Factsheet",
};
export const DEBT_STAT_LABELS = { ytm: "YTM", modified_duration: "Mod. duration" };
export const DEBT_REASON_COPY = {
  file_late: (month: string, house: string, batchDate: string) =>
    `${month}'s file from ${house} is not in yet. Holdings and credit quality are from ${batchDate}.`,
  no_footer: (basis: "factsheet" | "computed") =>
    basis === "factsheet" ? "Duration and yield are from the factsheet" : "computed from the rows",
  no_file_for_type: "We don't hold a portfolio file for this kind of fund yet.",
  no_rating_in_file: 'These rows have no rating in the file. They are counted as "Unrated".',
  price_unavailable: (lastNav: string) =>
    `No price available. Last NAV ${lastNav}. Not counted in your totals.`,
  low_confidence_class: "Debt \u00b7 from the name",
};
export const DEBT_UNKNOWN_PRC_REASON = "Alpha's files do not print the risk-class cell.";
export const DEBT_PROVENANCE_TITLE = "Where each number comes from";

export type TileId = "value" | "invested" | "gain" | "xirr" | "ter";

export const TILE_TITLES: Record<TileId, string> = {
  value: "Current value",
  invested: "Invested",
  gain: "Total gain",
  xirr: "XIRR",
  ter: "Expense ratio",
};

export const PERFORMANCE_PERIODS: readonly PerformancePeriod[] = [
  "1M",
  "3M",
  "6M",
  "1Y",
  "3Y",
  "5Y",
  "All",
];

export const DEFAULT_PERIOD: PerformancePeriod = "1Y";

export function unavailableText(reason: string | null | undefined): string {
  switch (reason) {
    case "no_history":
      return "No price history yet for this fund.";
    case "no_benchmark":
      return "No benchmark applies to this fund.";
    case "no_disclosure":
      return "Holdings not available yet for this fund house.";
    case "no_manager_data":
      return "Manager details not available for this fund house.";
    case "peers_unavailable":
      return "Category comparison is not available for this fund yet.";
    case "not_held":
      return "You don't hold this fund in this view.";
    default:
      return "Not available right now.";
  }
}

export const SINCE_LAUNCH_NOTE =
  "This fund is younger than the selected period, so the chart starts at its launch date.";

export function benchmarkNote(reason: string | null | undefined): string | null {
  if (reason === "no_benchmark") {
    return "No benchmark applies to this fund type, so only the fund line is shown.";
  }
  if (reason === "no_history") {
    return "Benchmark history is not available yet, so only the fund line is shown.";
  }
  return null;
}

export function columnHeader(column: string): string {
  if (column === "since_inception") return "Since inception";
  if (column === "since_first_investment") return "Since first investment";
  return column;
}

export function scoreSentence(word: string): string {
  switch (word) {
    case "Excellent":
      return "Outstanding returns for the risk taken, at a low cost.";
    case "Strong":
      return "Consistent performance, reasonable costs and strong portfolio quality.";
    case "Good":
      return "Solid returns with a few areas that could be better.";
    case "Average":
      return "Returns and risk are close to what similar funds offer.";
    case "Weak":
      return "Returns have trailed similar funds for the risk taken.";
    case "Poor":
      return "Returns and risk compare poorly with similar funds.";
    default:
      return "";
  }
}

export function scoreNoRingText(score: ScoreResponse): string | null {
  if (score.insufficient_history) {
    return "Not enough history to score this fund yet.";
  }
  if (score.category_unavailable) {
    return "This fund has no category to compare it with.";
  }
  if (score.thin_category) {
    return "Too few funds in this category for a reliable score.";
  }
  if (score.final_score === null) {
    return "No score available yet.";
  }
  return null;
}

export type RiskKey = "volatility" | "max_drawdown" | "sharpe" | "beta";

export interface RiskRowInfo {
  key: RiskKey;
  label: string;
  definition: string;
}

export const RISK_ROWS: readonly RiskRowInfo[] = [
  {
    key: "volatility",
    label: "Volatility",
    definition: "How much the fund's daily returns vary, annualised.",
  },
  {
    key: "max_drawdown",
    label: "Maximum drawdown",
    definition: "The largest fall from a peak to a low in the window.",
  },
  {
    key: "sharpe",
    label: "Sharpe ratio",
    definition: "Return above the risk-free rate for each unit of volatility.",
  },
  {
    key: "beta",
    label: "Beta (vs benchmark)",
    definition: "How far the fund moves with its benchmark: 1.0 moves with it.",
  },
];

export const RISK_NO_HISTORY_TEXT =
  "Not enough history to show risk figures yet. About a year of prices is needed.";
export const RISK_LIFE_WINDOW_NOTE =
  "This fund is younger than 3 years, so its whole history is used.";
export const BETA_DASH_NOTE =
  "Not enough overlapping history with the benchmark.";
export const COPY_FOLIO_FAILED = "Couldn't copy the folio number.";

export function riskUnavailableText(reason: string | null | undefined): string {
  if (reason === "no_history") {
    return RISK_NO_HISTORY_TEXT;
  }
  return unavailableText(reason);
}

export function ageTagText(tag: string | null | undefined): string | null {
  if (tag === "older_than_60_days") {
    return "This disclosure is more than 60 days older than the latest price, so the holdings may have changed.";
  }
  return null;
}

export function stockCountText(count: number): string {
  return count === 1 ? `${count} stock` : `${count} stocks`;
}

export type AllocationTab = "market_cap" | "sector" | "asset_type";

export const ALLOCATION_TABS: readonly { value: AllocationTab; label: string }[] =
  [
    { value: "market_cap", label: "Market Cap" },
    { value: "sector", label: "Sector" },
    { value: "asset_type", label: "Asset Type" },
  ];

export const SLICE_SHARE_LABEL: Record<AllocationTab, string> = {
  market_cap: "Share of classified equity",
  sector: "Share of the fund",
  asset_type: "Share of the fund",
};

export function marketCapLabel(label: string): string {
  if (/\sCap$/i.test(label)) {
    return label;
  }
  return `${label} Cap`;
}

export function allocationNote(
  tab: AllocationTab,
  iso: string,
  unclassified: string | null
): string {
  const tail = formatDataDateTail("holdings", iso);
  if (tab === "market_cap") {
    if (unclassified !== null) {
      return `Share of the classified equity part. Not shown: ${unclassified} of the fund (cash, debt, unlisted). Disclosure ${tail}.`;
    }
    return `Share of the classified equity part. Disclosure ${tail}.`;
  }
  if (tab === "sector") {
    return `Sector from the fund's disclosure, ${tail}.`;
  }
  return `Share of the fund's portfolio, ${tail}.`;
}

export const NO_INSIGHTS_TEXT = "Not enough data to draw insights yet";
export const SMART_INSIGHTS_SUBTITLE =
  "Key insights, risks and opportunities based on your portfolio.";
export const SCATTER_THIN_NOTE =
  "Few funds in this category, so this comparison is a rough guide.";
export const MANAGER_COMING_SOON_NOTE =
  "Photo, biography and strategy are coming soon.";

export const TONE_ICONS: Record<Tone, string> = {
  pos: "trending-up",
  warn: "triangle-alert",
  neg: "circle-alert",
  info: "info",
  neu: "minus",
};

export function factTitle(id: string): string {
  switch (id) {
    case "long_term_vs_category":
    case "peer_beat_years":
      return "Long-term performance";
    case "overlap":
      return "Overlap in your portfolio";
    case "manager_tenure":
      return "Fund management";
    case "expense_ratio_vs_category":
      return "Fund costs";
    case "top5_weight":
    case "top5_concentration":
      return "Top holdings";
    case "sector_concentration":
      return "Sector mix";
    case "market_cap_spread":
      return "Market-cap mix";
    case "volatility_vs_category":
      return "Volatility";
    case "lagging_years":
      return "Recent years";
    default:
      return "Insight";
  }
}

export const ROLLING_WINDOWS: readonly {
  value: RollingWindow;
  label: string;
}[] = [
  { value: 1, label: "1 Year" },
  { value: 3, label: "3 Years" },
  { value: 5, label: "5 Years" },
];

export const DEFAULT_ROLLING_WINDOW: RollingWindow = 3;

export function rollingUnavailableText(
  reason: string | null | undefined,
  windowYears: number
): string {
  if (reason === "no_history") {
    const years = windowYears === 1 ? "year" : "years";
    return `This fund has less than ${windowYears} ${years} of history, so there are no ${windowYears}-year rolling returns to show.`;
  }
  return unavailableText(reason);
}

export function bucketWord(bucket: PeriodReturnsResponse["bucket"]): string {
  switch (bucket) {
    case "week":
      return "weekly";
    case "month":
      return "monthly";
    case "quarter":
      return "quarterly";
    case "year":
      return "yearly";
  }
}

export function periodReturnsNote(
  bucket: PeriodReturnsResponse["bucket"],
  period: string
): string {
  const span = period === "All" ? "the whole history" : period;
  const base = `Bars are ${bucketWord(bucket)} for ${span}.`;
  if (bucket === "year") {
    return `${base} The current year is shown year to date.`;
  }
  return base;
}

export function tenureText(years: string | null | undefined): string | null {
  if (years == null || years === "") {
    return null;
  }
  return `${years} years`;
}

export function scatterCaption(
  count: number,
  start: string,
  end: string
): string {
  const noun = count === 1 ? "fund" : "funds";
  return `Returns and volatility from ${start} to ${end}. ${count} ${noun} compared, including this one.`;
}


// TODO(copy): Explore navigation labels and family not-held wording.
export const FUND_FRAME_COPY = {
  explore: "Explore",
  backToExplore: "Back to Explore",
  familyNotHeld: "Not held by anyone in your family",
  familyCombined: "View Family Combined",
  exploreNotFound: "We couldn't find this fund. The link may be wrong.",
} as const;

export function notHeldLine(memberName?: string): string {
  return memberName ? `Not held by ${memberName}` : FUND_FRAME_COPY.familyNotHeld;
}

export function heldByLine(names: readonly string[]): string {
  return `Held by ${names.join(", ")}.`;
}
