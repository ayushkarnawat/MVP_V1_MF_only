import { describe, expect, it } from "vitest";
import { exploreCopy } from "./exploreCopy";

describe("exploreCopy", () => {
  it("locks every static string to the approved OD-6 and S1/S2/S4/S4b/S22/S25 copy", () => {
    const { noFunds, noHeldFunds, states: _states, fitMessages: _fitMessages, fitCard: _fitCard, calculator: _calculator, fund: _fund, variant: _variant, ...strings } = exploreCopy;
    expect(_states).toBeDefined();
    expect(_fitMessages).toBeDefined();
    expect(_fitCard).toBeDefined();
    expect(_calculator).toBeDefined();
    expect(_fund).toBeDefined();
    expect(_variant).toBeDefined();
    expect(strings).toEqual({
      searchPlaceholder: "Search a fund, fund house or ISIN…",
      yourFunds: "Your funds",
      allFunds: "All funds",
      funds: "FUNDS",
      fundManagers: "FUND MANAGERS",
      stocks: "STOCKS",
      fundHouses: "FUND HOUSES",
      heldBadge: "You hold this",
      alreadyHeld: "You already hold this fund",
      notHeld: "Not in your portfolio",
      searchEmptyHelp: "Try the fund house name, the fund name, or an ISIN such as INF…",
      variantHint: "One row per fund. The plan is chosen on the fund page.",
      moveHint: "↑↓ move",
      openHint: "Enter open",
      closeHint: "Esc close",
      clearSearch: "Clear search",
      portfolioContext: "Your portfolio, for context",
      learn: "Learn",
      fitTitle: "Fit with your portfolio",
      fitLockedTitle: "See how this fund fits what you own",
      fitLockedDescription: "Add your statement to unlock overlap, shared stocks and which of your funds already hold them.",
      addStatement: "Add your statement →",
      consentTitle: "See how this fund fits what you already own.",
      consentDescription: "To show this, Unifolio compares this fund's stocks with the funds in your uploaded statements. It uses only data already in your account. Nothing is shared with the fund house or anyone else. You can turn this off at any time in Profile.",
      consentAccept: "Show me",
      consentDecline: "Not now",
      disclosureCaveat: "Based on the stocks each fund held in its latest monthly disclosure, which can be several weeks old.",
      overlapCaveat: "Overlap shows how much of this fund is in stocks you already own through your funds. A high number is not good or bad by itself; it shows how similar your holdings would be.",
      typeMore: "Type at least 2 letters to search.",
      searchError: "Search is unavailable.",
      searchErrorHelp: "You can keep typing.",
      searchRetry: "Try again.",
      tabs: {
        overview: "Overview", portfolio: "Portfolio", performance: "Performance", risk: "Risk",
        aumFlows: "AUM & Flows", fundManager: "Fund Manager", expenses: "Expenses", news: "News", schemeDetails: "Scheme Details",
      },
    });
    expect(noFunds("zzq")).toBe("No funds match “zzq”.");
    expect(noHeldFunds("nw flexi")).toBe("You do not hold any funds matching “nw flexi”.");
  });
});

it("pins S8 staleNotice exactly", () => {
  expect(exploreCopy.states.staleNotice.replace("{date}", "4 Nov 2026")).toBe("Prices as of 4 Nov 2026. Today’s update has not arrived yet.");
});

it("pins S8 why exactly", () => {
  expect(exploreCopy.states.why).toBe("Why?");
});

it("pins S8 staleHelp exactly", () => {
  expect(exploreCopy.states.staleHelp).toBe("Lists stay usable. Every figure keeps its own “as of” date.");
});

it("pins S8 unlock exactly", () => {
  expect(exploreCopy.states.unlock).toBe("ONE STEP TO UNLOCK");
});

it("pins S8 holdingsTitle exactly", () => {
  expect(exploreCopy.states.holdingsTitle).toBe("Top 10 holdings");
});

it("pins S8 holdingsUnavailable exactly", () => {
  expect(exploreCopy.states.holdingsUnavailable).toBe("Holdings not available yet");
});

it("pins S8 sectionUnavailable exactly", () => {
  expect(exploreCopy.states.sectionUnavailable).toBe("This fund house’s holdings file is not available to us yet. Other sections on this page are not affected.");
});

it("pins S8 limitedData exactly", () => {
  expect(exploreCopy.states.limitedData).toBe("Limited data");
});

it("pins S8 expenseMissing exactly", () => {
  expect(exploreCopy.states.expenseMissing).toBe("Expense ratio not available.");
});

it("pins S8 managerMissing exactly", () => {
  expect(exploreCopy.states.managerMissing).toBe("Manager details not available yet.");
});

it("pins S8 holdingsAsOf exactly", () => {
  expect(exploreCopy.states.holdingsAsOf.replace("{date}", "31 Aug")).toBe("Holdings as of 31 Aug.");
});

it("pins S8 underThreeYears exactly", () => {
  expect(exploreCopy.states.underThreeYears).toBe("Under 3 years");
});

it("pins S8 tooNew exactly", () => {
  expect(exploreCopy.states.tooNew.replace("{years}", "1")).toBe("Too new to show a 3 or 5 year return. Showing 1 year.");
});

it("pins S8 underOneYear exactly", () => {
  expect(exploreCopy.states.underOneYear).toBe("Funds under one year show no return figure.");
});

it("pins fit stillAnalysing exactly", () => { expect(exploreCopy.fitMessages.stillAnalysing).toBe("Your portfolio is still being analysed."); });

it("pins fit noDisclosure exactly", () => { expect(exploreCopy.fitMessages.noDisclosure).toBe("This fund house has not published holdings we can read."); });

it("pins fit truncated exactly", () => { expect(exploreCopy.fitMessages.truncated).toBe("Overlap is based on {counted} of {total} portfolio stocks. This number is a floor, not an exact value."); });

it("pins calculator labels and assumptions to S24 and S25", () => {
  expect(exploreCopy.calculator).toEqual({
    title: "What if I had invested?",
    sip: "SIP",
    lumpsum: "Lumpsum",
    amount: "Monthly amount",
    period: "Period",
    sipDate: "SIP date",
    stepUp: "Raise my SIP by",
    growth: "Growth of your investment",
    share: "Copy link to this result",
    save: "✎ Save to Journal",
    whatIf: "Try in What-If",
    assumptions: "Actual past prices of this plan and option. Units bought on the SIP date or the next working day. No tax, exit load or stamp duty taken off. Past performance may or may not be sustained in future.",
    tile: "₹5,000 a month since launch",
    open: "open calculator",
    fund: "Fund",
    benchmark: "Benchmark",
    category: "Category avg",
    sliderAmount: "Amount",
    threeYears: "3Y",
    fiveYears: "5Y",
    yourValue: "Your value",
    sameMoney: "Same money in",
    moneyPutIn: "Money put in",
    noFall: "No fall of more than 5% in this period.",
    realPastPrices: "real past prices",
    amountLumpsum: "One-time amount",
    tenYears: "10Y",
    fifteenYears: "15Y",
    maxPeriod: "Max",
    sipDayOption: "{day} of the month",
    monthly: "Monthly",
    quarterly: "Quarterly",
    frequency: "Frequency",
    stepUpSuffix: "every year",
    invested: "Invested",
    valueToday: "Value today",
    gain: "Gain",
    xirr: "XIRR",
    cagr: "CAGR",
    instalments: "{count} instalments",
    investedOn: "on {month}",
    asOf: "as of {month}",
    gainOnMoneyIn: "{pct}% on money put in",
    aYearSince: "a year, since {month}",
    sameMoneyBenchmark: "Same money in the benchmark ({amount})",
    insightFall: "The fund’s biggest fall in this period: {pct} by {month}. Staying invested through it is part of the result above.",
    tileInvested: "invested {amount}",
    unavailable: "The calculator could not use this fund’s price history. Other sections on this page are not affected."
});
});

it("pins fund page labels to S4 and S25", () => {
  expect(exploreCopy.fund).toEqual({
    glance: "Fund at a glance",
    nav: "NAV",
    size: "Fund size",
    cost: "Expense ratio",
    return3y: "3 year return",
    range: "52W high / low",
    score: "Unifolio Fund Score",
    rank: "Category rank",
    reportCard: "Fund report card",
    whatChanged: "What changed this month",
    simpleWords: "In simple words.",
    riskometer: "Riskometer",
    minimumSip: "Min SIP",
    note: "✎ Note"
});
});

it("pins the held via count to S4", () => { expect(exploreCopy.fitMessages.heldVia.replace("{count}", "3")).toBe("3 of your funds"); });

it("pins S10 title exactly", () => {
  expect(exploreCopy.variant.title).toBe("Choose a variant");
});

it("pins S10 count exactly", () => {
  expect(exploreCopy.variant.count.replace("{count}", "4")).toBe("4 variants of this fund");
});

it("pins S10 plan exactly", () => {
  expect(exploreCopy.variant.plan).toBe("Plan");
});

it("pins S10 direct exactly", () => {
  expect(exploreCopy.variant.direct).toBe("Direct");
});

it("pins S10 regular exactly", () => {
  expect(exploreCopy.variant.regular).toBe("Regular");
});

it("pins S10 held exactly", () => {
  expect(exploreCopy.variant.held.replace("{plan}", "Regular")).toBe("You hold the Regular plan");
});

it("pins S10 option exactly", () => {
  expect(exploreCopy.variant.option).toBe("Option");
});

it("pins S10 growth exactly", () => {
  expect(exploreCopy.variant.growth).toBe("Growth");
});

it("pins S10 idcwPayout exactly", () => {
  expect(exploreCopy.variant.idcwPayout).toBe("IDCW payout");
});

it("pins S10 idcwReinvest exactly", () => {
  expect(exploreCopy.variant.idcwReinvest).toBe("IDCW reinvest");
});

it("pins S10 unranked exactly", () => {
  expect(exploreCopy.variant.unranked).toBe("Payout (IDCW) and bonus options use the unit price, which does not include payouts. Their returns are shown with this note and they are not ranked.");
});

it("pins bonus exactly (not in S10, awaiting Claude's yes)", () => {
  expect(exploreCopy.variant.bonus).toBe("Bonus");
});

it("pins other exactly (not in S10, awaiting Claude's yes)", () => {
  expect(exploreCopy.variant.other).toBe("Other");
});

it("pins the shared pagination copy exactly", async () => {
  const { exploreListCopy } = await import("./exploreCopy");
  expect(exploreListCopy.paginationLabel).toBe("Pagination");
  expect(exploreListCopy.previous).toBe("Previous");
  expect(exploreListCopy.next).toBe("Next");
  expect(exploreListCopy.pageOf(2, 5)).toBe("Page 2 of 5");
});

it("pins each fit card string to S4 and S4b", () => {
  expect(exploreCopy.fitCard.lookThroughAsOf).toBe("Look-through as of {date}");
  expect(exploreCopy.fitCard.overlapByStock).toBe("overlap by stock");
  expect(exploreCopy.fitCard.shares).toBe("Shares");
  expect(exploreCopy.fitCard.sharesWith).toBe("with");
  expect(exploreCopy.fitCard.stocksOne).toBe("{count} stock");
  expect(exploreCopy.fitCard.stocksMany).toBe("{count} stocks");
  expect(exploreCopy.fitCard.descriptive).toBe("Descriptive only: it shows what you already own, not what to do.");
  expect(exploreCopy.fitCard.sharedStock).toBe("Shared stock");
  expect(exploreCopy.fitCard.inThisFund).toBe("In this fund");
  expect(exploreCopy.fitCard.inYourPortfolio).toBe("In your portfolio");
  expect(exploreCopy.fitCard.heldViaHeader).toBe("Held via");
  expect(exploreCopy.fitCard.chipAtLeast).toBe("At least");
  expect(exploreCopy.fitCard.chipSuffix).toBe("of its stocks overlap with the rest of your funds.");
  expect(exploreCopy.fitCard.consentFailed).toBe("We could not save your choice. Please try again.");
});

it("pins the S5 screener filter copy exactly", async () => {
  const { exploreScreenerCopy: copy } = await import("./exploreCopy");
  const { sizeValue, costValue, returnValue, historyValue, ...labels } = copy;
  expect(labels).toEqual({ filters: "Filters", reset: "Reset", category: "Category", plan: "Plan", fundHouse: "Fund house", fundSize: "Fund size", expenseRatio: "Expense ratio", threeYearReturn: "3Y return", history: "History", risk: "Risk", any: "Any", riskLow: "Low", riskModerate: "Moderate", riskHigh: "High" });
  expect(sizeValue("1000")).toBe("₹1000 Cr and above");
  expect(costValue("1.0")).toBe("up to 1.0%");
  expect(returnValue("15")).toBe("15% and above");
  expect(historyValue(1)).toBe("More than 1 year");
  expect(historyValue(3)).toBe("More than 3 years");
});

it("pins the generic section-unavailable title", () => {
  expect(exploreCopy.states.sectionUnavailableTitle).toBe("Not available right now");
});

it("pins the plural tooNew line and keeps it in step with the singular", () => {
  expect(exploreCopy.states.tooNewPlural.replace("{years}", "2")).toBe("Too new to show a 3 or 5 year return. Showing 2 years.");
  expect(exploreCopy.states.tooNewPlural.replace("years.", "year.")).toBe(exploreCopy.states.tooNew);
});
