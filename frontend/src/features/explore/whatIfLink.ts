import { paths } from "@/shell/nav/paths";

export function tryInWhatIfHref(schemeId: string): string {
  // buy is reserved for the not-held fund and is not read by What-If yet;
  // unknown parameters are ignored, so this lands on the unseeded Sell step.
  return `${paths.mutualFunds.whatIf()}?buy=${encodeURIComponent(schemeId)}`;
}
