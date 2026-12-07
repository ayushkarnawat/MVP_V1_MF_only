import { describe, expect, it } from "vitest";
import { exploreCopy } from "./exploreCopy";

describe("exploreCopy", () => {
  it("locks every static string to the approved OD-6 and S1/S2/S4/S4b/S22/S25 copy", () => {
    const { noFunds, noHeldFunds, ...strings } = exploreCopy;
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
