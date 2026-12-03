import { formatDataDateTail } from "../../../lib/dataDates";

// Sources: P3 Task 6, Task 2 fact lines; 2 Dec owner decisions. Templates take display props.

export const TAX_UNAVAILABLE = "We can't work out tax for this fund yet.";
export const SURCHARGE_NOT_INCLUDED = "Surcharge is not included.";
export const RECENT_PRICE_MISSING = "We don't have a recent price for this fund.";
export function navPriceLabel(date: string | null | undefined): string {
  const tail = formatDataDateTail("prices", date);
  return tail ? `NAV ${tail}` : "";
}
export const DISCLAIMER_LINE_1 = "This is a calculator, not a recommendation. You choose the funds and the returns.";
export const DISCLAIMER_BANNER = "This is a calculator, not a recommendation. You choose the funds and the returns. Nothing here suggests what to buy or sell.";
export const STANDARD_LINE = "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.";
export const PLEDGES_NOT_CHECKED = "Pledges not checked: your statement doesn't show them.";
export const FACT_OLDEST_LOTS = "Taken from the oldest lots across {n} folios.";
export const FACT_SIP = "An SIP of ₹{amount} runs on the {day}; future instalments are not part of this comparison";
export const FACT_SAME_HOUSE = "A switch inside the same fund house is still a sale for tax.";
export const FACT_REGULAR_TO_DIRECT = "Moving from a regular plan to the direct plan of the same fund is still a sale for tax.";
export const FACT_LOAD_ENDS = "Lot {n}: exit load ends in {d} days";
export const FACT_BECOMES_LONG = "Lot {n}: becomes long-term in {d} days";
export const BLOCKED_TEXT = { elss_lock_in: "Lock-in till {date}", unknown_date: "Purchase date unknown", pledged: "Pledged (lien)", redemption_blocked: "Redemption not allowed", nav_2018_missing: "31 Jan 2018 NAV missing" } as const;
export const WHAT_IF_ERRORS = {
  sale_over_holding: "That's more than you can sell.", horizon_out_of_range: "Choose between 1 and 30 years.",
  split_not_100: "The split must add up to 100%.", too_many_buys: "Pick up to three funds.",
  cagr_out_of_range: "Enter a return between -20% and 30%.", member_required: "Choose a family member first.",
  nav_2018_missing: "We don't have this fund's value on 31 Jan 2018, so we can't work out the tax on these units.",
} as const;
export const WHAT_IF_COPY = {
  title: "What-If", subtitle: "The tax and costs of a switch, worked out before you make it.",
  steps: ["Sell", "Replace", "Costs", "Assumptions", "Compare"],
  memberLine: "Tax is worked out per person (PAN), so What-If runs for one member at a time.",
  pickMember: "Whose funds do you want to test?", addSlab: "add your slab", slabMissing: "Set your tax slab to see the tax on debt fund gains.",
  loading: "Working it out…", error: "We couldn't work this out.", retry: "Try again", pdfDisabled: "Finish the comparison to download it.",
  sellFund: "Fund to sell", holding: "{Member} holds ₹{value} in {n} folios", sellBy: "Sell by", sellModes: ["Amount ₹", "Units", "% of holding"], amount: "Amount",
  remains: "{pct}% of this holding · ₹{rest} stays invested", anotherFund: "Sell from another fund too",
  lotsTitle: "Lots that would be sold (oldest first)", saleDate: "Sale date {date} · NAV {navDate}",
  lotHeaders: ["Lot", "Bought", "Cost for tax", "Value now", "Term", "Gain"], longGrandfathered: "Long · grandfathered", long: "Long", short: "Short",
  grandfatherValue: "{date} value (paid ₹{paid})", exitLoadAmount: "−₹{amount} exit load ({pct}%)", factsOnly: "Facts only. No advice on timing.", nextReplacement: "Next: choose replacement",
  blockedTitle: "Units that can't be used in this comparison", blockedBody: 'They stay in "Keep" and are left out of the sale. Nothing is guessed.', blockedHeaders: ["Fund · lot", "Value", "Why"],
  lockInFix: "3-year ELSS lock-in, per instalment", unknownFix: "Upload a full-history statement", pledgedFix: "Shown only when MF Central data has it",
  replacementTitle: "Where ₹{reinvestable} would go", workedOut: "Worked out on the Costs step", searchPlaceholder: "Search any fund by name", buyHeaders: ["Fund you chose", "Split", "Amount"], directGrowth: "Direct · Growth", total: "Total", searchTitle: "How the fund search works",
  searchExplanation: 'Funds are listed A–Z by name. We don\'t rank, score, sort by return or suggest anything, and there is no "switch now" button. You pick the funds.',
  back: "Back", nextCosts: "Next: costs", costsTitle: "From ₹{sale} sold to what you can reinvest",
  saleValue: "Sale value", exitLoad: "Exit load", stt: "STT", longTax: "Long-term gain tax", shortTax: "Short-term gain tax", cess: "Cess", stampDuty: "Stamp duty on the new purchase", reinvestable: "Reinvestable", costs: "Costs ₹{amount} ({pct}%)",
  settingsTitle: "Tax settings used", exemptionUsed: "LTCG exemption already used this year", exemptionSource: "from Tax & gains · edit", incomeBand: "Income band (for surcharge)", profileSource: "from Profile › Tax",
  rates: (iso: string | null | undefined) => {
    const date = formatDataDateTail("prices", iso);
    return date ? `Rates ${date} from the CA-approved rule table. Debt and specified funds would use your slab rate.` : "";
  }, nextAssumptions: "Next: assumptions",
  costsSelling: "Costs of selling", exitLoadUnknown: "We don't have {fund}'s exit load. Check the fund's factsheet and enter it, or confirm there is none.", exitLoadPlaceholder: "e.g. 1", percent: "%", required: "Required to continue", soldWithin: "If sold within", days: "{n} days", noExitLoad: "This fund has no exit load", sttRule: "STT ({rate}% on sale)", stampRule: "Stamp duty ({rate}% on the new purchase)",
  assumptions: "Your assumptions", keepReturn: "Yearly return if you keep {fund}", switchReturn: "Yearly return for the new fund ({fund})", returnPlaceholder: "Type a %", perYear: "% a year", ownEstimate: "Your own estimate. Past returns are not a guide.", compareOver: "Compare over", years: "{n} years", compare: "Compare",
  compareTitle: "Keep vs switch over {n} years", compareHeaders: ["Keep", "Switch", "Difference"], investedToday: "Invested today", yearlyReturn: "Yearly return (you entered)", valueAfter: "Value after {n} years", taxIfSold: "Tax if sold in year {n}", afterTax: "After-tax value",
  breakEven: "Switching comes out ahead only if the new funds return more than {rate}% a year. At equal returns, keeping ends ₹{amount} higher, because its tax is paid later.",
  saveJournal: "Save to Journal", changeAssumptions: "Change assumptions", pdf: "PDF", gridTitle: "After-tax difference (₹ lakh)", gridAxes: "rows: keep return · columns: switch return", gridLegend: "Outlined: your case. Green: switch ends higher. Orange: keep ends higher.", projectionTitle: "Difference if sold in each year (₹ lakh)",
} as const;
