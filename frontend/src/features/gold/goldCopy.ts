export const goldCopy = {
  title: "Gold", add: "Add gold", pastHoldings: "Past holdings", current: "Current",
  rateSource: "Unifolio gold rate (999)", rateTitle: "Unifolio gold rate · 999", perGram: "/ g",
  rateExplanation: "Unifolio's estimate of the 24K (999) gold price, before GST and making charges. Usually within 0.5% of the market benchmark. Jewellers' buy and sell prices differ.",
  rateMethod: "We work this out every morning from the public prices (NAVs) of {count} gold ETFs. Each one holds physical gold and, since April 2026, values it at India's exchange spot price. Each month we check how much gold each ETF says it holds.",
  etfsUsed: "ETFs used today", spread: "Spread between them", lastCheck: "Last RBI check", within: "within", purity22k: "22K (× 0.916)",
  steps: ["Type", "Details", "Review"],
  types: { sgb: "SGB", etf: "Gold ETF", fund: "Gold fund", physical: "Physical gold" },
  tiles: ["Total gold value", "Total invested", "Profit / loss", "Family gold XIRR", "Gold quantity", "SGB interest received", "Share of tracked wealth", "Next SGB maturity"],
  columns: ["Holding", "Owner", "Qty", "Invested", "Value", "Return", "XIRR"],
  disclaimer: "Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.",
  // TODO(copy): W2 and W3 wording needs owner approval before their packets.
  todoCopy: {
    roughPrompt: "Is this part of your rough entry of about {grams} g?",
    extraGold: "No, this is extra",
    unitSplit: "Units adjusted for {ratio} split on {date}",
    splitHelp: "Not right? Tell us",
  },
} as const;
