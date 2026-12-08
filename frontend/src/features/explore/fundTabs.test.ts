import { describe, expect, it } from "vitest";
import { fundTabs } from "./fundTabs";

describe("fundTabs", () => {
  it("keeps all nine tabs in drawing order and releases only Overview (Portfolio, Performance, Risk wait for X4, owner 8 Dec)", () => {
    expect(fundTabs).toEqual([
      { key: "overview", label: "Overview", ready: true },
      { key: "portfolio", label: "Portfolio", ready: false },
      { key: "performance", label: "Performance", ready: false },
      { key: "risk", label: "Risk", ready: false },
      { key: "aum-flows", label: "AUM & Flows", ready: false },
      { key: "fund-manager", label: "Fund Manager", ready: false },
      { key: "expenses", label: "Expenses", ready: false },
      { key: "news", label: "News", ready: false },
      { key: "scheme-details", label: "Scheme Details", ready: false },
    ]);
  });
});
