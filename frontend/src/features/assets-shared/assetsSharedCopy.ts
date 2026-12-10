export const assetsSharedCopy = {
  soon: "Soon",
  source: {
    purchase: "Purchase", self: "Self-estimated", broker: "Broker estimate",
    valuation_report: "Valuation report", ready_reckoner: "Ready Reckoner",
    index_estimate: "Index estimate", index_estimate_accepted: "Index estimate",
    rate_per_sqft: "Rate per sq ft", jeweller_quote: "Jeweller quote", manual_override: "Manual override",
  },
  status: {
    rough: "Rough", gift: "Gift · since received", estimated: "Estimated",
    indicative: "Indicative", lower_confidence: "Lower confidence", since_received: "Since received",
  },
  // TODO(copy): W1 wording needs owner approval before its packet.
  todoCopy: {
    returnsExclude: "Returns exclude {count} {holdings} without a cost ({value})",
    returnsExplanation: ". They are in the total value. Add what you paid, or let us estimate it, to include them.",
  },
  holding: "holding",
  holdings: "holdings",
  addCost: "Add a cost",
  close: "Close",
  steps: { back: "Back", continue: "Continue", review: "Review", save: "Save" },
  estimateDisclaimer: "Not a valuation; not for tax, loan, legal or sale purposes",
} as const;
