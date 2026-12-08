import { exploreCopy } from "./exploreCopy";

export interface FundTab {
  key: "overview" | "portfolio" | "performance" | "risk" | "aum-flows" | "fund-manager" | "expenses" | "news" | "scheme-details";
  label: string;
  ready: boolean;
}

export const fundTabs: FundTab[] = [
  { key: "overview", label: exploreCopy.tabs.overview, ready: true },
  { key: "portfolio", label: exploreCopy.tabs.portfolio, ready: false },
  { key: "performance", label: exploreCopy.tabs.performance, ready: false },
  { key: "risk", label: exploreCopy.tabs.risk, ready: false },
  { key: "aum-flows", label: exploreCopy.tabs.aumFlows, ready: false },
  { key: "fund-manager", label: exploreCopy.tabs.fundManager, ready: false },
  { key: "expenses", label: exploreCopy.tabs.expenses, ready: false },
  { key: "news", label: exploreCopy.tabs.news, ready: false },
  { key: "scheme-details", label: exploreCopy.tabs.schemeDetails, ready: false },
];
