import { describe, expect, it } from "vitest";
import { exploreCopy } from "./exploreCopy";

it("pins the approved other-option note", () => {
  expect(exploreCopy.variant.otherUnranked).toBe("Not ranked: we rank only options we can confirm are Growth.");
});


describe("exploreCopy", () => {
  it("locks every static string to the approved OD-6 and S1/S2/S4/S4b/S22/S25 copy", () => {
    const { noFunds, noHeldFunds, states: _states, fitMessages: _fitMessages, fitCard: _fitCard, calculator: _calculator, fund: _fund, variant: _variant, score: _score, category: _category, amc: _amc, ...strings } = exploreCopy;
    expect(_score).toBeDefined();
    expect(_category).toBeDefined();
    expect(_amc).toBeDefined();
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
      searchResultsCount: "{count} results",
      searchResultsCountOne: "1 result",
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
    dragOrType: "drag or type",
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
    tabsLabel: "Fund sections",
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
  expect(sizeValue("1000")).toBe("₹1,000 Cr and above");
  expect(sizeValue("100000")).toBe("₹1,00,000 Cr and above");
  expect(sizeValue("1000.25")).toBe("₹1,000.25 Cr and above");
  expect(costValue("1.0")).toBe("up to 1.0%");
  expect(returnValue("15")).toBe("15% and above");
  expect(historyValue(1)).toBe("More than 1 year");
  expect(historyValue(3)).toBe("More than 3 years");
});

it("pins score accessibleName exactly", () => { expect(exploreCopy.score.accessibleName).toBe("Fund score {score} out of 100"); });

it("pins score notRanked exactly", () => { expect(exploreCopy.score.notRanked).toBe("Not ranked"); });

it("pins score notScored exactly", () => { expect(exploreCopy.score.notScored).toBe("Not scored"); });

it("pins category crumbRoot exactly", () => { expect(exploreCopy.category.crumbRoot).toBe("Explore"); });

it("pins category crumbSeparator exactly", () => { expect(exploreCopy.category.crumbSeparator).toBe("›"); });

it("pins category crumbLabel exactly", () => { expect(exploreCopy.category.crumbLabel).toBe("Breadcrumb"); });

it("pins category title exactly", () => { expect(exploreCopy.category.title).toBe("{name} funds"); });

it("pins category subline exactly", () => { expect(exploreCopy.category.subline).toBe("{count} funds · {plan} plans · prices as of {date}"); });

it("pins category planDirect exactly", () => { expect(exploreCopy.category.planDirect).toBe("Direct"); });

it("pins category planRegular exactly", () => { expect(exploreCopy.category.planRegular).toBe("Regular"); });

it("pins category explainerTitle exactly", () => { expect(exploreCopy.category.explainerTitle).toBe("What this category is"); });

it("pins category explainerSource exactly", () => { expect(exploreCopy.category.explainerSource).toBe("Source: SEBI categorisation circular, {date}"); });

it("pins category readMore exactly", () => { expect(exploreCopy.category.readMore).toBe("Read more ▾"); });

it("pins category readLess exactly", () => { expect(exploreCopy.category.readLess).toBe("Read less ▴"); });

it("pins category colRank exactly", () => { expect(exploreCopy.category.colRank).toBe("Rank of {total}"); });

it("pins category colFund exactly", () => { expect(exploreCopy.category.colFund).toBe("Fund"); });

it("pins category col1y exactly", () => { expect(exploreCopy.category.col1y).toBe("1Y"); });

it("pins category col3y exactly", () => { expect(exploreCopy.category.col3y).toBe("3Y"); });

it("pins category col5y exactly", () => { expect(exploreCopy.category.col5y).toBe("5Y"); });

it("pins category colCost exactly", () => { expect(exploreCopy.category.colCost).toBe("Cost"); });

it("pins category colSize exactly", () => { expect(exploreCopy.category.colSize).toBe("Size (Cr)"); });

it("pins category colScore exactly", () => { expect(exploreCopy.category.colScore).toBe("Score"); });

it("pins category sortLabel exactly", () => { expect(exploreCopy.category.sortLabel).toBe("Sort: {column} ▾"); });

it("pins category sort3y exactly", () => { expect(exploreCopy.category.sort3y).toBe("3 year return"); });

it("pins category sort1y exactly", () => { expect(exploreCopy.category.sort1y).toBe("1 year return"); });

it("pins category sort5y exactly", () => { expect(exploreCopy.category.sort5y).toBe("5 year return"); });

it("pins category sortCost exactly", () => { expect(exploreCopy.category.sortCost).toBe("Cost"); });

it("pins category sortSize exactly", () => { expect(exploreCopy.category.sortSize).toBe("Size"); });

it("pins category sortName exactly", () => { expect(exploreCopy.category.sortName).toBe("Fund name"); });

it("pins category sortRank exactly", () => { expect(exploreCopy.category.sortRank).toBe("Rank"); });

it("pins category sortScore exactly", () => { expect(exploreCopy.category.sortScore).toBe("Score"); });

it("pins category footnote exactly", () => { expect(exploreCopy.category.footnote).toBe("Returns are CAGR for the {plan} plan to {date} (up to one year: absolute). Past performance may not be indicative of future results."); });

it("pins category emptyTitle exactly", () => { expect(exploreCopy.category.emptyTitle).toBe("No funds in this plan"); });

it("pins category emptyDescription exactly", () => { expect(exploreCopy.category.emptyDescription).toBe("Try the other plan to see available funds."); });

it("pins amc statsLine exactly", () => { expect(exploreCopy.amc.statsLine).toBe("{count} schemes · AUM ₹{total} Cr"); });

it("pins amc statsAvg exactly", () => { expect(exploreCopy.amc.statsAvg).toBe("Avg. 3Y return {pct}"); });

it("pins amc notFoundTitle exactly", () => { expect(exploreCopy.amc.notFoundTitle).toBe("Fund house not found"); });

it("pins amc notFoundDescription exactly", () => { expect(exploreCopy.amc.notFoundDescription).toBe("Return to Explore to browse fund houses."); });
it("pins S8 emptyFilterTitle exactly", () => {
  expect(exploreCopy.states.emptyFilterTitle).toBe("0 funds match");
});

it("pins S8 emptyFilterDescription exactly", () => {
  expect(exploreCopy.states.emptyFilterDescription).toBe("No funds match these filters.");
});

it("pins S8 emptyFilterHint exactly", () => {
  expect(exploreCopy.states.emptyFilterHint).toBe("Loosen cost or size, or reset the filters.");
});

it("pins S8 resetFilters exactly", () => {
  expect(exploreCopy.states.resetFilters).toBe("Reset filters");
});

import { exploreVariantCopy } from "./exploreCopy";

it("pins count", () => {
  expect(exploreVariantCopy.count).toBe("{count} variants");
});

it("pins held", () => {
  expect(exploreVariantCopy.held).toBe("You hold {plan}");
});

it("pins excludes", () => {
  expect(exploreVariantCopy.excludes).toBe("Excludes payouts");
});

it("pins ofPlan", () => {
  expect(exploreVariantCopy.ofPlan).toBe("of {plan}");
});

it("pins unranked", () => {
  expect(exploreVariantCopy.unranked).toBe("–");
});

it("pins direct", () => {
  expect(exploreVariantCopy.direct).toBe("Direct");
});

it("pins regular", () => {
  expect(exploreVariantCopy.regular).toBe("Regular");
});

it("pins growth", () => {
  expect(exploreVariantCopy.growth).toBe("Growth");
});

it("pins idcwPayout", () => {
  expect(exploreVariantCopy.idcwPayout).toBe("IDCW payout");
});

it("pins idcwReinvest", () => {
  expect(exploreVariantCopy.idcwReinvest).toBe("IDCW reinvest");
});

it("NEW: bonus", () => {
  expect(exploreVariantCopy.bonus).toBe("Bonus");
});

it("NEW: other", () => {
  expect(exploreVariantCopy.other).toBe("Other");
});

it("NEW: show", () => {
  expect(exploreVariantCopy.show).toBe("Show {count} variants of {fund}");
});

it("NEW: hide", () => {
  expect(exploreVariantCopy.hide).toBe("Hide variants of {fund}");
});

import { exploreWatchlistCopy } from "./exploreCopy";

it("pins explore", () => {
  expect(exploreWatchlistCopy.explore).toBe("Explore");
});

it("pins watchlist", () => {
  expect(exploreWatchlistCopy.watchlist).toBe("Watchlist");
});

it("pins title", () => {
  expect(exploreWatchlistCopy.title).toBe("Your watchlist");
});

it("pins subtitle", () => {
  expect(exploreWatchlistCopy.subtitle).toBe("{count} funds · prices as of {date}");
});

it("pins fund", () => {
  expect(exploreWatchlistCopy.fund).toBe("Fund");
});

it("pins nav", () => {
  expect(exploreWatchlistCopy.nav).toBe("NAV");
});

it("pins return1y", () => {
  expect(exploreWatchlistCopy.return1y).toBe("1Y");
});

it("pins return3y", () => {
  expect(exploreWatchlistCopy.return3y).toBe("3Y");
});

it("pins cost", () => {
  expect(exploreWatchlistCopy.cost).toBe("Cost");
});

it("pins changed", () => {
  expect(exploreWatchlistCopy.changed).toBe("What changed this month");
});

it("pins alerts", () => {
  expect(exploreWatchlistCopy.alerts).toBe("Alerts");
});

it("pins on", () => {
  expect(exploreWatchlistCopy.on).toBe("On");
});

it("pins off", () => {
  expect(exploreWatchlistCopy.off).toBe("Off");
});

it("pins noChanges", () => {
  expect(exploreWatchlistCopy.noChanges).toBe("No changes");
});

it("pins inWatchlist", () => {
  expect(exploreWatchlistCopy.inWatchlist).toBe("★ In your watchlist");
});

it("NEW: fundSingular", () => {
  expect(exploreWatchlistCopy.fundSingular).toBe("{count} fund");
});

it("NEW: add", () => {
  expect(exploreWatchlistCopy.add).toBe("☆ Add to watchlist");
});

it("NEW: addLabel", () => {
  expect(exploreWatchlistCopy.addLabel).toBe("Add {fund} to watchlist");
});

it("NEW: removeLabel", () => {
  expect(exploreWatchlistCopy.removeLabel).toBe("Remove {fund} from watchlist");
});

it("NEW: remove", () => {
  expect(exploreWatchlistCopy.remove).toBe("Remove");
});

it("NEW: alertsLabel", () => {
  expect(exploreWatchlistCopy.alertsLabel).toBe("Alerts for {fund}");
});

it("NEW: emptyTitle", () => {
  expect(exploreWatchlistCopy.emptyTitle).toBe("Your watchlist is empty");
});

it("NEW: emptyDescription", () => {
  expect(exploreWatchlistCopy.emptyDescription).toBe("Tap the star on a fund to follow it here.");
});

it("NEW: error", () => {
  expect(exploreWatchlistCopy.error).toBe("Could not update your watchlist. Try again.");
});

it("NEW: asOf", () => {
  expect(exploreWatchlistCopy.asOf).toBe("as of {date}");
});

it("NEW: section", () => {
  expect(exploreWatchlistCopy.section).toBe("watchlist");
});

it("NEW: footnote", () => {
  expect(exploreWatchlistCopy.footnote).toBe("");
});

it("pins compareSelected (owner 8 Dec, decision 15)", () => {
  expect(exploreWatchlistCopy.compareSelected).toBe("Compare selected ({count} of 3)");
});

import { exploreHomeV3Copy } from "./exploreCopy";

it("pins eyebrow", () => {
  expect(exploreHomeV3Copy.eyebrow).toBe("EXPLORE");
});

it("pins headline", () => {
  expect(exploreHomeV3Copy.headline).toBe("See the whole market, not just your own funds.");
});

it("pins watchlist", () => {
  expect(exploreHomeV3Copy.watchlist).toBe("★ Watchlist");
});

it("pins watchlistCount", () => {
  expect(exploreHomeV3Copy.watchlistCount).toBe("★ Watchlist ({count})");
});

it("pins schemes", () => {
  expect(exploreHomeV3Copy.schemes).toBe("{count} schemes");
});

it("pins aum", () => {
  expect(exploreHomeV3Copy.aum).toBe("AUM");
});

it("pins average", () => {
  expect(exploreHomeV3Copy.average).toBe("Cat. avg 3Y");
});

it("pins held", () => {
  expect(exploreHomeV3Copy.held).toBe("You hold {count}");
});

it("pins heading", () => {
  expect(exploreHomeV3Copy.heading).toBe("{category}: top 5 by {criterion}");
});

it("pins criterion3y", () => {
  expect(exploreHomeV3Copy.criterion3y).toBe("3-year return");
});

it("pins measure3y", () => {
  expect(exploreHomeV3Copy.measure3y).toBe("3Y");
});

it("pins measure1y", () => {
  expect(exploreHomeV3Copy.measure1y).toBe("1Y");
});

it("pins measure5y", () => {
  expect(exploreHomeV3Copy.measure5y).toBe("5Y");
});

it("pins measureRisk", () => {
  expect(exploreHomeV3Copy.measureRisk).toBe("Risk-adj.");
});

it("pins footnote", () => {
  expect(exploreHomeV3Copy.footnote).toBe("Direct Growth plans with 3 years of prices, ranked by 3-year return as of {date}. A ranking of past returns, not a recommendation. Category average {average}.");
});

it("pins portfolioTitle", () => {
  expect(exploreHomeV3Copy.portfolioTitle).toBe("Your portfolio, for context");
});

it("pins familyCombined", () => {
  expect(exploreHomeV3Copy.familyCombined).toBe("Family Combined");
});

it("pins portfolioSentence", () => {
  expect(exploreHomeV3Copy.portfolioSentence).toBe("You hold {funds} funds in {categories} categories. Funds you hold carry a “You hold” badge everywhere in Explore.");
});

it("NEW: groups", () => {
  expect(exploreHomeV3Copy.groups).toBe("Category groups");
});

it("NEW: criterion1y", () => {
  expect(exploreHomeV3Copy.criterion1y).toBe("1-year return");
});

it("NEW: criterion5y", () => {
  expect(exploreHomeV3Copy.criterion5y).toBe("5-year return");
});

it("NEW: criterionRisk", () => {
  expect(exploreHomeV3Copy.criterionRisk).toBe("risk-adjusted return");
});

it("NEW: scheme", () => {
  expect(exploreHomeV3Copy.scheme).toBe("1 scheme");
});

it("NEW: indexNote", () => {
  expect(exploreHomeV3Copy.indexNote).toBe("Index funds are not ranked here.");
});

it("NEW: emptyTitle", () => {
  expect(exploreHomeV3Copy.emptyTitle).toBe("No funds in this group yet");
});

it("NEW: emptyDescription", () => {
  expect(exploreHomeV3Copy.emptyDescription).toBe("Funds appear here once their prices and figures are stored.");
});

it("NEW: emptyCategory", () => {
  expect(exploreHomeV3Copy.emptyCategory).toBe("No fund in this category has {years} of prices yet.");
});

it("NEW: section", () => {
  expect(exploreHomeV3Copy.section).toBe("categories");
});

it("NEW: footnote1y", () => {
  expect(exploreHomeV3Copy.footnote1y).toBe("Direct Growth plans with 1 year of prices, ranked by 1-year return as of {date}. A ranking of past returns, not a recommendation.");
});

it("NEW: footnote5y", () => {
  expect(exploreHomeV3Copy.footnote5y).toBe("Direct Growth plans with 5 years of prices, ranked by 5-year return as of {date}. A ranking of past returns, not a recommendation.");
});

it("NEW: footnoteRisk", () => {
  expect(exploreHomeV3Copy.footnoteRisk).toBe("Direct Growth plans with 3 years of prices, ranked by risk-adjusted return as of {date}. A ranking of past returns, not a recommendation.");
});

it("NEW: fundsSuffix", () => {
  expect(exploreCopy.states.fundsSuffix).toBe("funds");
});

it("pins the generic section-unavailable title", () => {
  expect(exploreCopy.states.sectionUnavailableTitle).toBe("Not available right now");
});

it("pins the plural tooNew line and keeps it in step with the singular", () => {
  expect(exploreCopy.states.tooNewPlural.replace("{years}", "2")).toBe("Too new to show a 3 or 5 year return. Showing 2 years.");
  expect(exploreCopy.states.tooNewPlural.replace("years.", "year.")).toBe(exploreCopy.states.tooNew);
});

it("pins every approved scenario string", async () => {
  const { exploreScenarioCopy } = await import("./exploreCopy");
  expect(exploreScenarioCopy).toEqual({
    title: "How this fund did in past market events",
    storedOn: "Stored results as of {date}",
    colScenario: "Market event",
    colReturn: "Change in NAV",
    period: "{start} to {end}",
    ongoingFrom: "From {start}, ongoing",
    estimateChip: "Estimate",
    estimatedFrom: "Estimated from the average of {group} funds.",
    estimatedGeneric: "Estimated from a comparable group of funds.",
    notExisting: "This fund did not exist then.",
    noData: "No data for this period.",
    footnote: "Each figure is the change in the fund's NAV from the start to the end of the event, not a yearly rate. Past performance may not be indicative of future results.",
  });
});

it("pins every stock lookup string", async () => {
  const { exploreStockCopy } = await import("./exploreCopy");
  expect(exploreStockCopy).toEqual({
    crumbRoot: "Explore",
    heldBy: "Held by {n} funds",
    heldByOne: "Held by 1 fund",
    basis: "among funds with published holdings",
    colFund: "Fund",
    colWeight: "Weight",
    col1y: "1Y",
    col3y: "3Y",
    col5y: "5Y",
    colCost: "Cost",
    colSize: "Size (Cr)",
    colAsOf: "Holdings as of",
    footnote: "Returns are CAGR for the {plan} plan to {date} (up to one year: absolute). Past performance may not be indicative of future results.",
    notFoundTitle: "We do not have this stock.",
    notFoundDescription: "Check the ISIN, or search for the stock by name.",
    noHoldingsTitle: "No fund lists this stock.",
    noHoldingsDescription: "None of the funds with published holdings lists it in its latest disclosure.",
  });
});

it("pins every similar funds string", async () => {
  const { exploreSimilarCopy } = await import("./exploreCopy");
  expect(exploreSimilarCopy).toEqual({
    title: "Similar funds",
    subline: "Same category, in order of shared stocks",
    colFund: "Fund",
    col1y: "1Y",
    col3y: "3Y",
    colCost: "Cost",
  });
});

it("pins every exploreScreenerPageCopy string exactly", async () => {
  const { exploreScreenerPageCopy } = await import("./exploreCopy");
  expect(exploreScreenerPageCopy).toEqual({
  "title": "Screener",
  "subline": "Filter the whole catalogue. Funds with a recent price only.",
  "matchCount": "{n} funds match",
  "matchCountOne": "1 fund matches",
  "colFund": "Fund",
  "col1y": "1Y",
  "col3y": "3Y",
  "col5y": "5Y",
  "colCost": "Cost",
  "colSize": "Size (Cr)",
  "colRisk": "Risk",
  "colScore": "Score",
  "sortLabel": "Sort: {column} ▾",
  "chipSize": "Size ≥ ₹{x} Cr",
  "chipCost": "Cost ≤ {x}%",
  "chipReturn": "3Y ≥ {x}%",
  "chipRisk": "Risk: {band}",
  "chipHistory": "History: {label}",
  "showing": "Showing {from} to {to} of {total}.",
  "removeFilter": "Remove filter: {name}",
  "appliedLabel": "Applied filters",
  "resultsLabel": "Screener results",
  "noFundsTitle": "No funds to show yet",
  "noFundsDescription": "The fund list is not ready yet. Try again later.",
  "sortLabels": {
    "ret_3y": "3Y return",
    "ret_1y": "1Y return",
    "ret_5y": "5Y return",
    "cost": "Cost",
    "size": "Size",
    "name": "Fund name",
    "score": "Score"
  }
});
});

it("pins every exploreCompareCopy string exactly", async () => {
  const { exploreCompareCopy } = await import("./exploreCopy");
  expect(exploreCompareCopy).toEqual({
  "title": "Compare funds",
  "subline": "Up to three funds, side by side. The funds are in the address, so you can share it.",
  "addFund": "+ Add a fund",
  "remove": "× remove",
  "rowPlanCategory": "Plan, category",
  "rowReturns": "1Y / 3Y / 5Y",
  "rowReturn3y": "3Y return",
  "rowVolatility": "Volatility, 3Y",
  "rowDrawdown": "Max drawdown, 3Y",
  "rowCost": "Expense ratio",
  "rowSize": "Fund size",
  "rowPairs": "Overlap with each other",
  "rowPortfolio": "Overlap with your portfolio",
  "rowHeld": "You hold",
  "yes": "Yes",
  "no": "No",
  "footnotePlan": "{plan} plans, to {date}.",
  "footnoteDate": "Prices to {date}.",
  "footnoteDisclaimer": "Past performance may not be indicative of future results.",
  "footnoteOverlap": "Overlap is by stock, from holdings files as of {dates}.",
  "added": "Added",
  "add": "Add",
  "trayTitle": "Compare tray",
  "trayCount": "{n} of 3",
  "trayGo": "Compare side by side →",
  "pairLine": "{a} – {b}: {pct}%",
  "pairUnavailable": "{a} – {b}: not available ({reason})",
  "reasonNoDisclosure": "holdings not published",
  "reasonNoStockHoldings": "no stock holdings",
  "portfolioNeedsStatement": "Needs your statement",
  "portfolioNeedsConsent": "Needs your consent on a fund page",
  "portfolioNotAnalysed": "Not analysed yet",
  "portfolioNoDisclosure": "No holdings published",
  "addHint": "Enter add",
  "addFull": "Compare takes up to 3 funds. Remove one to add another.",
  "emptyTitle": "Pick funds to compare",
  "emptyDescription": "Add up to three funds to see them side by side.",
  "tooMany": "This link had more than 3 funds. Showing the first 3.",
  "notFoundTitle": "One of these funds could not be found.",
  "invalidTitle": "This link is not valid.",
  "removeFund": "Remove {name} from the comparison",
  "trayRemove": "Remove {name} from the compare tray",
  "trayNeedTwo": "Add at least two funds.",
  "trayFallbackName": "Selected fund",
  "sizeCr": "{amount} Cr",
  "toggleAdd": "+ Compare",
  "toggleIn": "In compare",
  "toggleFull": "Compare is full",
  "rowTop10": "Top 10 weight",
  "rowManager": "Manager, since",
  "managerNotAvailable": "Not available yet"
});
});

it("pins the approved month picker copy", async () => {
  const { exploreMonthPickerCopy } = await import("./exploreCopy");
  expect(exploreMonthPickerCopy.label).toBe("Month");
  expect(exploreMonthPickerCopy.notHeld("Jul 2026", "before_history_start")).toBe("Jul 2026, before our records start");
  expect(exploreMonthPickerCopy.notHeld("Jul 2026", "not_disclosed")).toBe("Jul 2026, not published by the fund house");
});


it("pins every exploreOverviewExtrasCopy string exactly", async () => {
  const { exploreOverviewExtrasCopy } = await import("./exploreCopy");
  expect(exploreOverviewExtrasCopy).toEqual({
  reportSub: "vs similar funds",
  tagLabels: { returns: "Returns", consistency: "Consistency", risk: "Risk", cost: "Cost", fund_size: "Fund size", manager: "Manager" },
  returnsLine: "Better than {pct} of {category} funds (3Y)",
  returnsLineCategoryAsShown: "Better than {pct} of {category} (3Y)",
  consistencyLine: "Beat its benchmark in {wins} of {total} rolling 3Y periods",
  riskometerLine: "{word} on the SEBI riskometer",
  riskLevelLine: "Moves up and down more than {pct} of similar funds",
  costLine: "Cheaper than {pct} of similar funds",
  sizeLine: "Larger than {pct} of similar funds",
  managerLine: "Managing this fund for {years} years",
  managerValue: "{years} yrs",
  disclaimer: "Neutral descriptions from comparison with similar funds, not advice.",
  howTagsSet: "How tags are set",
  howTagsBody: "Each tag compares this fund with {peers} funds in the same category and plan. The words say where the fund sits, not whether that is good or bad.",
  smallPeerGroup: "Compared with a small group of {peers} funds.",
  poolUnderMinimum: "Too few similar funds to compare yet.",
  missing: {
    history_under_3_years: "Under 3 years of returns.",
    history_under_48_months: "Needs 4 years of prices.",
    no_category_benchmark: "No benchmark for this category.",
    no_risk_data: "No risk data yet.",
    no_cost_data: "Expense ratio not available.",
    no_size_data: "Fund size not available.",
    no_manager_rows: "Manager details not available yet.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  contextTitle: "Key numbers against similar funds",
  contextLabels: { ret_3y: "3Y return", sharpe_3y: "Sharpe ratio", volatility_3y: "Standard deviation", max_drawdown_3y: "Max drawdown", ter: "Expense ratio" },
  contextBetter: "Better than {pct} of similar funds",
  contextNoPlacement: "Too few similar funds to compare.",
  compare: "{month} vs {previous}",
  newStocks: "+ {n} new stocks",
  newStock: "+ 1 new stock",
  exitedStocks: "− {n} stocks exited",
  exitedStock: "− 1 stock exited",
  sectorUp: "▲ {sector} exposure up",
  sectorDown: "▼ {sector} exposure down",
  managerSame: "= Same fund manager",
  managerChanged: "≠ Fund manager changed",
  managerJoined: "{names} joined.",
  managerLeft: "{names} left.",
  costSame: "= Expense ratio unchanged",
  costUp: "▲ Expense ratio up from {from} to {to}",
  costDown: "▼ Expense ratio down from {from} to {to}",
  noPreviousMonth: "Nothing to compare yet: we hold only one month of this fund's holdings.",
  objectiveLine: "The scheme's own documents say it aims for: {objective}",
  sourceLine: "Source: scheme documents. Not a suggestion of who should invest.",
});
});


it("pins every explorePerformanceCopy string exactly", async () => {
  const { explorePerformanceCopy } = await import("./exploreCopy");
  expect(explorePerformanceCopy).toEqual({
  rollingTitle: "Rolling {window} returns",
  windowLabels: { 12: "1Y", 36: "3Y", 60: "5Y", 84: "7Y", 120: "10Y" },
  tileLabels: { average: "Average", best: "Best", worst: "Worst", share_positive: "Positive", median: "Median", share_beating_benchmark: "Beat benchmark", category_median: "Category median" },
  ofPeriods: "of periods",
  period: "{first} to {last}, {n} periods",
  benchmarkLine: "Benchmark: {label}",
  benchmarkReasons: {
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    benchmark_stale: "The benchmark's prices are out of date.",
  },
  categoryMedianMissing: "Not available yet.",
  historyShort: "Needs {needed} months of prices; this fund has {held}.",
  unavailable: {
    no_prices: "No price history for this fund yet.",
    prices_stale: "Prices are out of date. These figures return after the next update.",
    price_data_invalid: "This fund's price history could not be read.",
    no_prices_in_52_weeks: "No prices in the last 52 weeks.",
  },
  tenYearTitle: "10 year return",
  thisFund: "This fund",
  benchmark: "Benchmark",
  difference: "Difference",
  tenYearPeriod: "{start} to {end}, a year on average",
  tenYearShort: "Needs 10 years of prices. Prices start {date}.",
  rangeTitle: "52-week range",
  rangeText: "{low} – {high}",
  todayLine: "· today {nav} ({pct} below high)",
  todayAtHigh: "· today {nav}, at its 52-week high",
  rangeDates: "Low on {low}, high on {high}.",
  navNote: "NAV alone does not show whether a fund is cheap or expensive.",
  rangeChartName: "Where today's NAV sits in its 52-week range",
  rangeCaption: "The bar runs from the lowest to the highest NAV of the last 52 weeks; the mark is today's NAV.",
});
});


it("pins every exploreExpensesCopy string exactly", async () => {
  const { exploreExpensesCopy } = await import("./exploreCopy");
  expect(exploreExpensesCopy).toEqual({
  tileDirect: "Direct plan",
  tileRegular: "Regular plan",
  tileCategory: "Category median ({plan})",
  tileCategoryNoPlan: "Category median",
  tileChange: "Change in 12 months",
  changeUp: "▲ {pct}",
  changeDown: "▼ {pct}",
  changeSame: "= no change",
  changeShort: "Needs 12 months of history.",
  categoryReasons: {
    metrics_not_ready: "Not worked out yet.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  historyTitle: "Expense ratio history",
  historySub: "monthly, from AMFI",
  historyFrom: "History from {month}",
  historyChartName: "Expense ratio each month, Direct and Regular plans",
  historyCaption: "Each line is one plan's yearly fee, month by month, as AMFI publishes it.",
  historyTable: { caption: "Total expense ratio by month", month: "Month", ratio: "Expense ratio (%)", empty: "Not available" },
  unavailable: "No expense ratio history for this fund yet.",
  longRunTitle: "Cost over {years} years",
  longRunSub: "{principal} at an assumed {rate} gross return",
  endsAt: "Ends at",
  lineThisFund: "This fund ({plan})",
  lineCategory: "Category median ({plan})",
  lineOtherPlan: "{plan} plan",
  illustration: "An illustration with an assumed return, not a forecast.",
  longRunUnknown: "We cannot show this without the plan and its expense ratio.",
  longRunChartName: "What the same money could grow to under each expense ratio",
  longRunCaption: "Same money, same assumed return; only the yearly fee differs, so the gap is the cost.",
});
});

it("pins every approved exploreHoldingsTrackerCopy string", async () => {
  const { exploreHoldingsTrackerCopy } = await import("./exploreCopy");
  expect(exploreHoldingsTrackerCopy).toEqual({
  compare: "vs {previous}",
  compareGap: "vs {previous}, the nearest earlier month we hold",
  historyFrom: "History from {month}",
  historySource: "From our stored history of past disclosures.",
  countLabels: { new: "New {n}", exited: "Exited {n}", increased: "Increased {n}", decreased: "Decreased {n}", unchanged: "Unchanged {n}", renamed: "Renamed {n}" },
  noComparison: "No earlier month we hold to compare with.",
  tableTitle: "Stock holdings",
  asOf: "disclosure as of {date}",
  columns: { stock: "Stock", sector: "Sector", weight: "Weight", previous: "Prev.", change: "Change", shares: "Shares", status: "Status" },
  badge: { increased: "▲ Added", decreased: "▼ Trimmed", new: "New", unchanged: "No change", exited: "Exited", renamed: "Renamed", demerger: "Demerger", no_comparison: "Not compared" },
  badgeRenamed: "Renamed, was {was}",
  bigMove: "Big move",
  showAll: "Show all {n} stocks",
  summary: { top5: "Top 5 weight", top10: "Top 10 weight", count: "Number of stocks", biggest: "Biggest increase" },
  summaryExited: "{n} exited",
  biggestDelta: "{delta} pts",
  monthNotHeld: "No holdings for {month}.",
  notHeldReasons: { before_history_start: "This month is before our records start.", not_disclosed: "The fund house did not publish this month." },
  noEquity: "This fund holds no stocks, so there are no stock changes to show.",
});
});

it("pins every approved exploreAllocationCopy string", async () => {
  const { exploreAllocationCopy } = await import("./exploreCopy");
  expect(exploreAllocationCopy).toEqual({
  assetTitle: "Asset allocation",
  assetLabels: { equity: "Equity {pct}", debt: "Debt {pct}", cash: "Cash {pct}", other: "Other {pct}" },
  capTitle: "Market-cap split",
  capLabels: { large: "Large {pct}", mid: "Mid {pct}", small: "Small {pct}", other: "Other {pct}" },
  mixTitle: "How the mix changed",
  mixSubLimited: "last {n} months (more needs stored history)",
  mixSub: "last {n} months",
  mixChartName: "Large-cap share each month",
  mixCaption: "Large-cap share, {from} to {to}. Month by month.",
  historyFrom: "History from {month}",
  vsTitle: "Sector weights vs category",
  vsLegend: "| = category average",
  vsDifference: "{pts} pts vs category",
  vsChartName: "Sector weights of this fund against the category average",
  vsCaption: "Each bar is the fund's share in a sector; the mark is the average of similar funds.",
  vsReasons: {
    pool_under_minimum: "Too few similar funds to compare.",
    no_equity_holdings: "This fund holds no stocks to compare by sector.",
    metrics_not_ready: "The category average is not worked out yet.",
  },
  rotationTitle: "Sector rotation",
  rotationSub: "{n} months, weight change in points",
  monthsOptions: { 12: "12 months", 24: "24 months", 36: "36 months" },
  rotationChartName: "Change in each sector's weight, month by month",
  rotationCaption: "Each cell is the change in a sector's weight from the month before, in percentage points.",
});
});

it("pins every approved exploreAumFlowsCopy string", async () => {
  const { exploreAumFlowsCopy } = await import("./exploreCopy");
  expect(exploreAumFlowsCopy).toEqual({
  tileLatest: "Current AUM",
  crore: "₹{value} Cr",
  averageOf: "{month} average",
  tileGrowth: "1Y growth",
  growthShort: "Needs a year of history.",
  tileHighest: "Highest AUM",
  tileOutflow: "Biggest outflow",
  estimated: "estimated",
  noOutflow: "No period with money taken out.",
  chartTitle: { amfi_quarterly: "AUM change each quarter", disclosure_monthly: "AUM change each month" },
  chartSub: "₹ Cr, split by cause (flows are estimated)",
  legendMarket: "Market movement",
  legendFlow: "Estimated net investor flow",
  chartName: "Change in fund size, split into market movement and estimated investor flow",
  segment: "{label}, {period}: {value}",
  method: "Estimated flow = change in average AUM minus what the market return alone would have added. AMFI does not publish this per scheme; the estimate carries that label.",
  flowReasons: {
    first_point: "No estimate: first period we hold.",
    no_price_history: "No estimate: no price history for this period.",
    gap_over_quarter: "No estimate: the gap since the last figure is too long.",
    no_price_near_period_end: "No estimate: no price near the end of this period.",
  },
  tableTitle: "AUM history",
  tableSub: { amfi_quarterly: "average AUM, quarterly", disclosure_monthly: "AUM, monthly" },
  columns: { period: { amfi_quarterly: "Quarter", disclosure_monthly: "Month" }, aum: "AUM (Cr)", change: "Change", growth: "Growth" },
  unavailable: "Fund size history is not available for this fund.",
  });
});

import { exploreNewsCopy, exploreScoreCardCopy, exploreMethodologyCopy } from "./exploreCopy";

it("pins every approved exploreNewsCopy string", () => {
  expect(exploreNewsCopy).toEqual({
  filtersLabel: "Filter updates",
  chips: { all: "All", manager_change: "Manager change", strategy: "Strategy", portfolio: "Portfolio", regulatory: "Regulatory", flows: "Flows" },
  kindLabels: { manager_change: "Manager change", strategy: "Strategy", portfolio: "Portfolio", regulatory: "Regulatory", flows: "Flows", other: "Other" },
  official: "Official",
  meta: "{source} · {date}",
  read: "↗",
  readName: "Read “{headline}” at the source",
  filteredEmpty: "No {kind} updates in the last 12 months.",
  noUpdates: "No news or updates for this fund in the last 12 months.",
});
});

it("pins every approved exploreScoreCardCopy string", () => {
  expect(exploreScoreCardCopy).toEqual({
  cardTitle: "Unifolio Fund Score",
  cardSub: "vs similar {category} funds",
  peersChartName: "Scores of the {peers} funds in {category}, this fund marked",
  peersCaption: "Each mark is one fund in the same category and plan. The highlighted mark is this fund.",
  methodLink: "How is this calculated",
  asOf: "Score as of {date} · method {version}",
  rank: "Rank {rank} of {peers} · {category}, {plan} plans · as of {date}",
  barLabels: {
    rolling_returns: "Rolling returns", beats_benchmark: "Beats benchmark", market_capture: "Market capture",
    information_ratio: "Information ratio", sortino: "Sortino", valuation: "Valuation", cost: "Cost",
  },
  weight: "{weight}% weight",
  barNeutral: "Neutral: not enough data for this part.",
  notes: {
    provisional: "Provisional: under 7 years of history, scored on 3 years",
    data_incomplete: "Some data is missing: {metrics}.",
    small_peer_group: "Only {n} funds in this group",
    held: "Being reviewed",
  },
  notScored: {
    plan_unknown: "Not scored: plan type unknown",
    out_of_scope: "Not scored yet: our score covers diversified equity funds for now",
    small_group: "Not scored: fewer than 6 funds in this group",
    history_under_3_years: "Not scored: under 3 years of history",
    data_missing: "Not scored: too much data missing",
    no_published_score: "Not scored yet.",
  },
  growthTwin: "Scored on the Growth plan of this fund",
  changeUp: "▲ {change} since {date}",
  changeDown: "▼ {change} since {date}",
  changeSame: "= unchanged since {date}",
});
});

it("pins every approved exploreMethodologyCopy string", () => {
  expect(exploreMethodologyCopy).toEqual({
  methodTitle: "How the Unifolio Fund Score works",
  methodVersion: "Method version {version}",
  methodMissing: "The method description is not available right now.",
});
});

it("pins every approved exploreTermTipCopy string", async () => {
  const { exploreTermTipCopy } = await import("./exploreCopy");
  expect(exploreTermTipCopy).toEqual({
  open: "About {label}",
});
});

it("pins every approved exploreRiskCopy string", async () => {
  const { exploreRiskCopy } = await import("./exploreCopy");
  expect(exploreRiskCopy).toEqual({
  metricLabels: {
    volatility_3y: "Standard deviation", sharpe_3y: "Sharpe ratio", sortino: "Sortino ratio", beta: "Beta",
    max_drawdown_3y: "Max drawdown", down_capture: "Downside capture", alpha: "Alpha", up_capture: "Upside capture",
    information_ratio: "Information ratio", r_squared: "R-squared",
  },
  metricHints: {
    volatility_3y: "Lower is steadier", sharpe_3y: "Higher is better", sortino: "Higher is better", beta: "1 = moves with market",
    max_drawdown_3y: "Smaller fall is better", down_capture: "Below 100 is better", alpha: "vs benchmark", up_capture: "Above 100 is higher",
    information_ratio: "Higher is better", r_squared: "1 = follows the benchmark closely",
  },
  placementBetter: "Better than {pct} of similar funds",
  placementMedian: "Category median {median}",
  placementReasons: {
    window_shorter_than_peers: "Not compared: this fund has a shorter record than its peers.",
    pool_under_minimum: "Too few similar funds to compare.",
  },
  metricReasons: {
    not_computable: "Could not be worked out from the prices we hold.",
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    risk_free_series_missing: "The risk-free rate series is missing.",
  },
  smallPeerGroup: "Compared with a small group of {n} funds.",
  notRanked: "Too few similar funds to compare.",
  provisional: "Provisional: based on {used} of {months} months of prices.",
  growthTwin: "Figures are for the Growth option of this fund.",
  unavailable: {
    metrics_not_ready: "Risk figures are not ready yet.",
    history_under_24_months: "Needs at least 2 years of prices.",
  },
  peersTitle: "Against peers",
  peersSub: "3Y, {plan}",
  peersSubNoPlan: "3Y",
  peersColumns: { fund: "Fund", sd: "SD", sharpe: "Sharpe", maxDd: "Max DD" },
  thisFund: "This fund",
  valuationTitle: "Valuation",
  valuationSub: "portfolio, as of {date}",
  valuationColumns: { fund: "This fund", category: "Category", benchmark: "Benchmark" },
  valuationRows: { pe: "P/E", pb: "P/B" },
  fundPeMissing: "Not shown when we have prices for under 60% of the fund's stocks.",
  noIndexPe: "The benchmark's P/E is not available.",
  categoryFunds: "Category: average of {n} funds.",
});
});

it("pins every approved exploreManagerCopy string", async () => {
  const { exploreManagerCopy } = await import("./exploreCopy");
  expect(exploreManagerCopy).toEqual({
  source: "from factsheets, {month}",
  roleLine: "{role}, {amc}",
  facts: { since: "Managing this fund since", others: "Other funds managed", experience: "Total experience", education: "Education, past firms" },
  sinceValue: "{month} ({years} yrs)",
  dataUnavailable: "Data unavailable",
  qualificationsAsOf: "as of {date}",
  trackTitle: "Track record during tenure",
  trackSub: "vs benchmark, annualised",
  thisFund: "This fund",
  trackChartName: "Return above or below the benchmark on each fund this manager runs",
  trackCaption: "Bar = years managed on each fund.",
  trackReasons: {
    since_unknown: "Start date not known.",
    tenure_not_started: "Not started yet.",
    no_price_history: "No price history for this period.",
    tenure_under_1_year: "Under a year: no return shown.",
    no_category_benchmark: "No benchmark for this category.",
    benchmark_history_short: "The benchmark's history is too short.",
    benchmark_stale: "The benchmark's prices are out of date.",
  },
  clipped: "Measured from {date}, when our price history starts.",
});
});

it("pins every approved exploreSchemeFactsCopy string", async () => {
  const { exploreSchemeFactsCopy } = await import("./exploreCopy");
  expect(exploreSchemeFactsCopy).toEqual({
  title: "Scheme details",
  sourceKinds: { sid: "source: scheme information document", kim: "source: key information memorandum", factsheet: "source: factsheet" },
  asOf: "as of {date}",
  rows: { launch: "Launch date", benchmark: "Benchmark", minimum: "Min. lumpsum / SIP", lock_in: "Lock-in", redemption: "Redemption paid in", objective: "Objective" },
  minimumValue: "{lumpsum} / {sip}",
  lockInNone: "None",
  lockInMonths: "{n} months",
  redemptionDays: "{n} working days",
  factsReasons: {
    no_source: "We do not hold this fund's scheme documents yet.",
    nothing_extracted: "We could not read the facts from this fund's documents.",
  },
  exitTitle: "Exit load",
  exitColumns: { redeemed: "Redeemed", load: "Load" },
  withinYear: "Within 1 year",
  withinYears: "Within {n} years",
  withinDays: "Within {n} days",
  afterYear: "After 1 year",
  afterYears: "After {n} years",
  afterDays: "After {n} days",
  anyTime: "Any time",
  exitNil: "Nil",
  effective: "Effective from {date}",
  exitUnknown: "Exit load not in the documents we hold.",
  taxTitle: "Taxation",
  taxSub: "general; rates by holding period",
  taxColumns: { held: "Held", treatment: "Treatment" },
  heldUpTo: "Up to {n} months",
  heldOver: "Over {n} months",
  shortTerm: "Short term, as per current rules",
  longTerm: "Long term, as per current rules",
  slabBased: "Taxed at your income-tax slab rate, whatever the holding period.",
  taxDisclaimer: "Tax depends on your situation. Consult a tax adviser. Rules as of {date}.",
  taxUnavailable: "Tax rules for this kind of fund are not in our table yet.",
});
});

import { exploreGlanceCopy } from "./exploreCopy";

it("pins the H4-17 glance copy exactly as drafted", () => {
  expect(exploreGlanceCopy).toEqual({
  rankValue: "{rank} of {peers}",
  rankBasis: "3Y return",
  rankReasons: { not_ranked: "Not ranked", history_under_3_years: "Needs 3 years of prices" },
  minSipLumpsum: "Lumpsum {amount}",
  benchmarkLabel: "Benchmark",
  beatsBy: "beats it by {pct} (3Y)",
  trailsBy: "trails it by {pct} (3Y)",
  levelWith: "level with it (3Y)",
  benchmarkReasons: { history_under_3_years: "Needs 3 years of prices", short_history: "Needs more price history" },
  navPriceNote: "A NAV of {nav} isn’t cheaper or dearer than one of {tenTimes}: it is just the price of one unit. Compare returns, not NAVs.",
  navPriceNoteGeneric: "A fund’s NAV isn’t cheap or dear: it is just the price of one unit. Compare returns, not NAVs.",
});
});

import { exploreGrowthReturnsCopy } from "./exploreCopy";
it("pins the H4-18 mockup and drafted NEW strings", () => {
  expect(exploreGrowthReturnsCopy).toEqual({
  growthTitle: "Growth of ₹10,000",
  growthSub: "NAV analysis",
  periodLabels: { "1M": "1M", "3M": "3M", "6M": "6M", "1Y": "1Y", "3Y": "3Y", "5Y": "5Y", "10Y": "10Y", max: "Max" },
  legendFund: "Fund",
  legendBenchmark: "Benchmark",
  legendCategory: "Category avg",
  growthChartName: "Value of ₹10,000 over the chosen period, this fund and its benchmark",
  growthCaption: "₹10,000 put in on {start} would be {fund} on {end}; in the benchmark, {benchmark}.",
  growthCaptionNoBenchmark: "₹10,000 put in on {start} would be {fund} on {end}.",
  growthClamped: "Prices start {date}, so the chart starts there.",
  returnsTitle: "Returns",
  returnsSub: "{plan} plan, to {date}",
  returnsSubNoPlan: "To {date}",
  columnLabels: { "1M": "1M", "6M": "6M", "1Y": "1Y", "3Y": "3Y", "5Y": "5Y", "10Y": "10Y", since_launch: "Since launch" },
  rowLabels: { fund: "This fund", benchmark: "Benchmark", category: "Category avg", difference: "Difference" },
  returnsNote: "Up to 1 year: total return. Longer periods: yearly average (annualised).",
  categoryAsOf: "Category avg of {peers} similar funds, as of {date}.",
});
});
