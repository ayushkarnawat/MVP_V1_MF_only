export const realEstateCopy = {
  title: "Real Estate", add: "Add property",
  steps: ["Basics", "Cost and value", "Income and loan"],
  tiles: ["Total property value", "Property loans", "Net real estate wealth", "Annual rental income", "Total invested cost"],
  tabs: ["Valuation", "Rent", "Loan", "Notes"],
  todayValue: "Today's value", selfEstimated: "Self-estimated", valuationReport: "Valuation report",
  referenceTitle: "Ready Reckoner reference", referenceOnly: "Reference only",
  referenceExplanation: "Reference rate for stamp duty, not market value",
  disclaimer: "Property values are estimates based on the source and date shown and may differ from the price achievable on sale. Ready Reckoner and third-party values are reference figures only. Rental yields are gross or net as labelled and do not account for taxes. This is not a valuation report.",
  // TODO(copy): W5, W6, W9 and W10 wording needs owner approval before their packets.
  todoCopy: {
    worthToday: "Worth about today?", duplicate: "Is this the same flat?",
    indexExplanation: "Your value moved with the NHB {city} city index; your home may differ. This is not a valuation.",
    indexRevised: "The index was revised.", keepFixed: "Keep my value fixed",
    fixedExplanation: "With this on, net worth uses your typed value, however old, and we keep reminding you.",
  },
} as const;
