const DIRECT_PLAN_GROWTH_SUFFIX = /\s+-\s+Direct\s+Plan\s+-\s+Growth(?:\s+(?:Option|Plan))?\s*$/i;

export const DIRECT_PLAN_NOTE = "All funds are Direct Plan - Growth unless another plan is named.";

export function shortFundName(name: string): string {
  return name.replace(DIRECT_PLAN_GROWTH_SUFFIX, "");
}
