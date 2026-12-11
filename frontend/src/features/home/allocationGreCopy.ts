export const allocationGreCopy = {
  source: {
    tabSource: "By source",
    tabHolding: "By holding",
    labels: {
      manual: "Gold module (SGB, ETF, physical)",
      mf_folios: "Gold Fund, from MF statement",
      gold_inside_other_funds: "Gold inside other funds (look-through)",
    },
    // Sources outside the gold module; Gold keeps its own labels above.
    otherLabels: {
      mutual_funds: "Mutual funds",
      manual: "Added by you",
      quick_capture: "Quick entry",
      import: "Imported",
    },
    mfCountedOnce: "Gold Fund is counted once. It is not also in Mutual Funds here.",
    lookThroughApproximate: "Look-through is approximate and updates monthly with fund disclosures.",
  },
  tiles: {
    gold: "Gold",
    realEstate: "Real Estate",
    trackedWealth: "of tracked wealth · {value} of {total}",
    netOfLoans: "of tracked wealth · net of loans",
    notTracked: "Not yet tracked",
    notTrackedClasses: "Equity, FDs",
    notTrackedHint: "add later to complete net worth",
    footnote: "Tracked wealth is the sum of what you have added so far. It becomes net worth once every asset class is live.",
  },
} as const;
