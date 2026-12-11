export const goldDashboardCopy = {
  holdingsHeading: "Holdings",
  filters: {
    label: "Type",
    all: "All",
    sgb: "SGB",
    etf: "ETF",
    fund: "Fund",
    physical: "Physical",
  },
  allocation: {
    title: "By gold type",
    hint: "current value",
    legend: {
      sgb: "SGB",
      etf: "Gold ETF",
      fund: "Gold Fund",
      physical: "Physical",
    },
  },
  familyTotal: "Family total",
  fine: "fine",
  units: "u",
  about: "about",
  hint: {
    physicalRough: "Physical · rough entry",
    physicalGift: "Physical · gift",
  },
  tileSub: {
    allCashFlows: "all cash flows",
    fineEquivalent: "fine gold equivalent",
    includesWithoutCost: "includes {count} without a cost",
    withCost: "with a cost",
  },
  empty: {
    badge: "Nothing added yet",
    title: "Track every gram your family owns",
    subtitle: "SGB, gold ETF, gold fund and jewellery in one place, valued daily.",
    fundsTitle: "Gold funds appear by themselves",
    fundsBody: "If you imported a mutual fund statement, gold funds in it will show here with no typing.",
    import: "Import a statement",
    handTitle: "Add it by hand",
    handBody: "Under a minute. Pick the type, we fill in the rest.",
    dematTitle: "Upload a demat statement",
    dematBody: "Brings in ETFs and SGBs in one step.",
    comingSoon: "Coming soon",
  },
  unavailable: {
    price: "Price unavailable. Add your jeweller's quote.",
  },
  error: {
    message: "We could not load your gold. Your data is safe.",
    retry: "Try again",
  },
  dash: "\u2013",
  todo: {
    noValueTitle: "Not enough information to work this out yet",
  },
} as const;
