import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { analyticsMfB, assetAllocation } from "../../../features/mutual-funds/fixtures/mfB";
import { yourDebt } from "../../../features/mutual-funds/fixtures/yourDebt";
import { analyticsStore } from "../../../features/mutual-funds/data/analyticsStore";
import { PrintModeProvider } from "../../../lib/printMode";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import { PRINT_SECTIONS } from "../../sectionRegistry";
import { PrintSettledContext } from "../../usePrintSettled";
import "../allocationPrint";

const mocks = vi.hoisted(() => ({ getAnalyticsScope: vi.fn(), retryAnalyticsScope: vi.fn() }));
vi.mock("../../../features/mutual-funds/api", () => mocks);
vi.mock("../../../features/auth/session", () => ({ getToken: () => "invented-print-token" }));

function response(withDebt: boolean) {
  const data = analyticsMfB();
  const asset = assetAllocation();
  if (withDebt) asset.debt = yourDebt();
  else delete asset.debt;
  data.sections.asset_allocation!.payload = { members: [], asset_allocation: asset };
  return data;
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
beforeEach(() => { analyticsStore.invalidate(); Object.values(mocks).forEach(mock => mock.mockReset()); });
afterEach(() => { cleanup(); analyticsStore.invalidate(); });

it("prints the debt card under the asset-class section when debt look-through exists", async () => {
  mocks.getAnalyticsScope.mockResolvedValue(response(true));
  const view = mount("allocation-asset-class");
  const card = await screen.findByTestId("print-debt-card");
  expect(card.textContent?.length).toBeGreaterThan(0);
  await waitFor(() => expect(view.settled).toHaveBeenCalledWith("allocation-asset-class", true));
});
it("omits the debt card when the asset allocation has no debt block", async () => {
  mocks.getAnalyticsScope.mockResolvedValue(response(false));
  const view = mount("allocation-asset-class");
  await waitFor(() => expect(view.settled).toHaveBeenCalledWith("allocation-asset-class", true));
  expect(screen.queryByTestId("print-debt-card")).toBeNull();
});
it("omits the debt card on other allocation sections even when debt exists", async () => {
  mocks.getAnalyticsScope.mockResolvedValue(response(true));
  const view = mount("allocation-market-cap");
  await waitFor(() => expect(view.settled).toHaveBeenCalledWith("allocation-market-cap", true));
  expect(screen.queryByTestId("print-debt-card")).toBeNull();
});
