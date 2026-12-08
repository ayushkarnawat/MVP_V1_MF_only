export type TermKey = "volatility_3y" | "sharpe_3y" | "sortino" | "beta" | "max_drawdown_3y" | "down_capture" | "alpha" | "up_capture" | "information_ratio" | "r_squared" | "pe" | "pb" | "expense_ratio" | "aum" | "flows" | "nav" | "tracking_error";

// New copy drafted by Claude and approved by the owner, 8 Dec 2026.
export const exploreTerms: Record<TermKey, string> = {
  volatility_3y: "How much the fund's daily returns swing around their average, scaled to a yearly figure; a bigger number means a bumpier ride.",
  sharpe_3y: "Return earned above a risk-free rate for each unit of ups and downs; higher means more return for the swings taken.",
  sortino: "Like the Sharpe ratio, but it counts only the falls, not the rises.",
  beta: "How much the fund tends to move when its benchmark moves; 1 means it moves in step.",
  max_drawdown_3y: "The largest fall from a high point to a later low in the period shown.",
  down_capture: "How much of the benchmark's fall the fund took in down months; below 100 means it fell less.",
  alpha: "The return the fund made above or below what its benchmark's movement would explain.",
  up_capture: "How much of the benchmark's rise the fund caught in up months; above 100 means it rose more.",
  information_ratio: "The fund's extra return over its benchmark divided by how unevenly that extra return arrived.",
  r_squared: "How closely the fund's moves follow its benchmark, from 0 (not at all) to 1 (exactly).",
  pe: "Price to earnings: what the fund's stocks cost for each rupee of yearly profit, weighted by holding.",
  pb: "Price to book: what the fund's stocks cost for each rupee of company net worth, weighted by holding.",
  expense_ratio: "The yearly fee taken from the fund's assets, shown as a percent of the money invested.",
  aum: "Assets under management: the total money the fund manages for all its investors.",
  flows: "An estimate of money investors put in or took out, worked out as the change in size minus market movement.",
  nav: "Net asset value: the price of one unit of the fund, published once each business day.",
  tracking_error: "How far an index fund's return wandered from its index; smaller means it follows the index closely.",
};
