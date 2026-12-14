import { describe, expect, it } from "vitest";
import { fundTabs } from "./fundTabs";

describe("fundTabs", () => {
  it("keeps all nine tabs in drawing order and releases every tab (the last five ready at the X4 integration step)", () => {
    expect(fundTabs).toEqual([
      { key: "overview", label: "Overview", ready: true },
      { key: "portfolio", label: "Portfolio", ready: true },
      { key: "performance", label: "Performance", ready: true },
      { key: "risk", label: "Risk", ready: true },
      { key: "aum-flows", label: "AUM & Flows", ready: true },
      { key: "fund-manager", label: "Fund Manager", ready: true },
      { key: "expenses", label: "Expenses", ready: true },
      { key: "news", label: "News", ready: true },
      { key: "scheme-details", label: "Scheme Details", ready: true },
    ]);
  });
});
