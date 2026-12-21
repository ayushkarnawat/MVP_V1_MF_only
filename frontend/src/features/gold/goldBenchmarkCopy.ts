export const goldBenchmarkCopy = {
  benchmark: {
    title: "Gold itself",
    badge: "benchmark",
    rows: {
      "1Y": "1 year",
      "3Y": "3 years",
      "5Y": "5 years",
      "10Y": "10 years",
    },
    perYear: "a year",
    note: "Unifolio gold rate history, derived from gold ETF NAVs since 2007",
  },
  sameMoney: {
    title: "Your gold vs plain 24K gold",
    familyXirr: "Your family gold XIRR",
    sameRupees: "Same rupees in 24K gold",
    sameDates: "same dates",
  },
  month: {
    title: "This month",
    up: "Your gold is up",
    down: "Your gold is down",
    flat: "Your gold is flat",
    mid: "this month. The gold rate rose",
    midDown: "this month. The gold rate fell",
    midFlat: "this month. The gold rate was flat",
    since: "since {date}",
  },
  excluded: {
    note: "{count} holdings excluded from this comparison",
  },
} as const;
