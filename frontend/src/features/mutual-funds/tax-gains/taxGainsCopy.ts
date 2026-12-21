// 07/01–04, RX/03; approved additions from owner-decisions-latest.md (2 Dec).
export const TAX_GAINS_COPY = {
  taxUnavailable: "We can't work out tax for this fund yet.", nav2018Missing: "31 Jan 2018 NAV missing", surchargeNotIncluded: "Surcharge is not included.",
  createReport: "Create report", year: "FY {year} (Apr–Mar)", rules: "Rules {version}. Estimates only, not tax advice.",
  // Tax D3: an Owner changed the rules in admin after the CA review; never claim the CA reviewed them.
  rulesChanged: "Rules {version} · changed after the CA's review",
  st: "Realised short-term", lt: "Realised long-term", tax: "Estimated tax", unrealised: "Unrealised gain",
  equitySt: "Equity STCG at {rate}%", exemption: "₹{exempt} exempt · ₹{taxable} taxable", cessIncluded: "Incl. {rate}% cess · indicative", unrealisedSplit: "₹{lt} long-term · ₹{st} short-term",
  byAmc: "Realised gains by fund house", longTerm: "Long-term", shortTerm: "Short-term", estimate: "How the estimate is worked out",
  ltAbove: "LTCG above ₹{exemption} at {rate}%", debtGains: "Debt fund gains at your slab", debtGainsAtRate: "Debt fund gains at your slab, {rate}%", cess: "Cess {rate}%", setSlab: "Set your tax slab",
  lots: "Lots sold this year", realised: "Realised", unrealisedView: "Unrealised", headers: ["Fund", "Bought", "Sold", "Units", "Cost", "Sale value", "Term", "Gain"],
  unrealisedHeaders: ["Fund", "Bought", "Units", "Cost", "Value", "Term", "Gain", "Long-term on"], ltChip: "LT", stChip: "ST", grandfathered: "LT · grandfathered", unknown: "Unknown", needsDate: "Needs date",
  unknownOne: "1 sale can't be counted yet.", unknownMany: "{n} sales can't be counted yet.",
  unknownDetail: "{fund} units were in {member}'s opening balance, so the statement has no purchase date or cost. Upload an older statement that covers the purchase.",
  fetchSinceInception: "Fetch since inception", slabBanner: "Debt fund gains are taxed at your income-tax slab.", addSlab: "Add your tax regime and slab", slabBannerEnd: "to include them in the estimate.",
  nothingSold: "Nothing sold", unusedExemption: "₹{amount} exemption unused", noSales: "No sales this year", noSalesTitle: "No sales in FY {year} so far",
  noSalesBody: "When you redeem or switch, the gains and tax estimate appear here. Your unrealised gains are shown above.", previousYear: "See FY {year}",
  createReportHint: "makes the full Capital Gains & Tax Report with the lot-wise schedule. It is kept in Vault › Reports.",
  loading: "Loading your gains…", error: "We couldn't load your gains.", retry: "Try again",
  // Tax D4 (new copy; the owner may replace the partial wording).
  partialSales: "Partial: some sales are not included.", partialHoldings: "Partial: some holdings are not included.",
  estimatePartial: "Partial: some sales are not included in this estimate.",
  notIncludedTitle: "Not included in these totals", notIncludedSold: "Sold", notIncludedHeld: "Held",
  notIncludedBody: "We can't work these out yet, so they are left out of the totals above. Everything else is counted as usual.",
  standardLine: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.",
} as const;
