import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as fx from "../../../features/mutual-funds/fixtures";
import { debtClosedFunds, debtNotCounted } from "../../../features/mutual-funds/fixtures/debtHoldings";
import { analyticsMfB, analyticsMfBMember } from "../../../features/mutual-funds/fixtures/mfB";
import { analyticsStore } from "../../../features/mutual-funds/data/analyticsStore";
import { PrintModeProvider } from "../../../lib/printMode";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import { PRINT_SECTIONS } from "../../sectionRegistry";
import { PrintSettledContext } from "../../usePrintSettled";
import "../overviewPrint";

const mocks = vi.hoisted(() => ({ getPortfolioSynopsis: vi.fn(), getHoldingsBundle: vi.fn(), getAllocation: vi.fn(), getSips: vi.fn(), getHistoryPoints: vi.fn(), getAnalyticsScope: vi.fn(), retryAnalyticsScope: vi.fn(), getSipsMonthly: vi.fn(), getWealthSeries: vi.fn(), getWealthBenchmarks: vi.fn(), getCoverageGaps: vi.fn() }));
vi.mock("../../../features/mutual-funds/api", () => mocks);
vi.mock("../../../features/auth/session", () => ({ getToken: () => "invented-print-token" }));

function bundle(extra: { notCounted?: unknown[]; closed?: boolean } = {}) {
  const realized = fx.aggregateHoldings().realized_summary;
  const closedFunds = extra.closed ? debtClosedFunds() : [];
  return {
    holdings: fx.holdings(), consolidated: undefined, members: structuredClone(fx.MEMBERS),
    xirr: { lifetime: "0.1612", current: "0.148", disclaimers: { lifetime: null, current: null } },
    realized: { ...realized!, funds: [...realized!.funds, ...closedFunds] },
    notCounted: extra.notCounted ?? [],
  };
}
function mount(id: string) {
  const settled = vi.fn<(id: string, ready: boolean) => void>();
  const view = render(<PrintModeProvider value={{ folios: "none", dataDates: true }}>
    <ScopeContext.Provider value={{ viewMode: "aggregate", memberId: null, members: [], scopeKey: "aggregate", setMember: () => {}, setAggregate: () => {}, refreshMembers: () => {} }}>
      <PrintSettledContext.Provider value={settled}>{PRINT_SECTIONS[id].render()}</PrintSettledContext.Provider>
    </ScopeContext.Provider>
  </PrintModeProvider>);
  return { ...view, settled };
}
beforeEach(() => {
  analyticsStore.invalidate(); Object.values(mocks).forEach(mock => mock.mockReset());
  mocks.getAllocation.mockResolvedValue(fx.allocation().allocation);
  mocks.getSips.mockResolvedValue(fx.sips().sips); mocks.getHistoryPoints.mockResolvedValue([]);
  mocks.getAnalyticsScope.mockImplementation((scope: string) => Promise.resolve(scope === "combined" ? analyticsMfB() : analyticsMfBMember()));
});
afterEach(() => { cleanup(); analyticsStore.invalidate(); });

it("prints the not-counted banner when funds are not counted", async () => {
  mocks.getHoldingsBundle.mockResolvedValue(bundle({ notCounted: debtNotCounted() }));
  mount("overview-mutual-funds");
  const banner = await screen.findByTestId("print-not-counted");
  expect(banner).toHaveTextContent("Gamma FMP Series 144");
});
it("omits the not-counted banner when the list is empty", async () => {
  mocks.getHoldingsBundle.mockResolvedValue(bundle());
  const view = mount("overview-mutual-funds");
  await waitFor(() => expect(view.settled).toHaveBeenCalledWith("overview-mutual-funds", true));
  await screen.findByTestId("foot-value");
  expect(screen.queryByTestId("print-not-counted")).toBeNull();
});
it("prints closed holdings when a matured fund exists", async () => {
  mocks.getHoldingsBundle.mockResolvedValue(bundle({ closed: true }));
  mount("overview-mutual-funds");
  const block = await screen.findByTestId("print-closed-holdings");
  expect(block).toHaveTextContent("Gamma FMP Series 288");
  expect(block.querySelector("button")).toBeNull();
});
it("omits closed holdings when no fund has a closed reason", async () => {
  mocks.getHoldingsBundle.mockResolvedValue(bundle());
  const view = mount("overview-mutual-funds");
  await waitFor(() => expect(view.settled).toHaveBeenCalledWith("overview-mutual-funds", true));
  await screen.findByTestId("foot-value");
  expect(screen.queryByTestId("print-closed-holdings")).toBeNull();
});
